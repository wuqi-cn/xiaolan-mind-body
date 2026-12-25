# -*- coding: utf-8 -*-
"""小澜状态文件的地基（2026-12-25 第 0 步）：跨进程锁 + 原子写。

背景：state.json 的 world_model 曾从 v2 被旧数据覆回 v1。save_json 虽然用
os.replace 做原子替换，但「读→改→写」之间没有锁，临时文件名又是固定的
（并发时抢同一个 .tmp）。现在：
  · 会写的命令，整个读改写都在 file_lock(状态文件) 里；
  · 临时文件名带 pid+随机数，fsync 后 os.replace；
  · 残留锁按 pid 判断（拿不准就宁可等）；锁可重入（同线程同一把）。
"""
import errno
import json
import os
import secrets
import threading
import time
from pathlib import Path

_TLS = threading.local()
DEFAULT_TIMEOUT = 8.0
STALE_SECONDS = 60.0


def _held():
    d = getattr(_TLS, "held", None)
    if d is None:
        d = {}
        _TLS.held = d
    return d


def pid_alive(pid):
    """跨平台判断进程是否还活着；拿不准时返回 True（宁可等，不乱抢锁）。"""
    try:
        pid = int(pid)
    except Exception:
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            k32 = ctypes.windll.kernel32
            h = k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                err = ctypes.get_last_error()
                return err == 5  # ACCESS_DENIED：进程在，只是没权限
            try:
                code = ctypes.c_ulong()
                ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
                return bool(ok) and code.value == 259  # STILL_ACTIVE
            finally:
                k32.CloseHandle(h)
        except Exception:
            return True
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError as e:
        return e.errno not in (errno.ESRCH,)
    except Exception:
        return True


def _read_lock(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return None


def _try_break_stale(lock_path, stale):
    """锁过期且 pid 不在/不知道 pid → 清掉。返回是否已清。"""
    try:
        age = time.time() - lock_path.stat().st_mtime
    except OSError:
        return True
    if age < stale:
        return False
    info = _read_lock(lock_path)
    pid = (info or {}).get("pid")
    if pid is None or not pid_alive(pid):
        try:
            lock_path.unlink()
            return True
        except OSError:
            return False
    return False


class FileLock:
    """可重入（同线程同一把）的跨进程文件锁。"""

    def __init__(self, target, timeout=DEFAULT_TIMEOUT, stale=STALE_SECONDS, poll=0.02):
        self.target = Path(target).resolve()
        self.lock_path = self.target.with_name(self.target.name + ".lock")
        self.timeout = float(timeout)
        self.stale = float(stale)
        self.poll = float(poll)

    def acquire(self):
        key = str(self.lock_path)
        held = _held()
        if key in held:
            held[key] += 1
            return self
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.time() + self.timeout
        while True:
            try:
                fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump({"pid": os.getpid(), "at": time.strftime("%Y-%m-%d %H:%M:%S"),
                               "target": str(self.target)}, fh, ensure_ascii=False)
                held[key] = 1
                return self
            except FileExistsError:
                if _try_break_stale(self.lock_path, self.stale):
                    continue
                if time.time() >= deadline:
                    info = _read_lock(self.lock_path)
                    raise TimeoutError("状态文件被占用（%s）：锁 %s，pid=%s，等了 %.1fs" % (
                        self.target.name, str(self.lock_path), (info or {}).get("pid"), self.timeout))
                time.sleep(self.poll)

    def release(self):
        key = str(self.lock_path)
        held = _held()
        if key not in held:
            return
        held[key] -= 1
        if held[key] > 0:
            return
        del held[key]
        try:
            info = _read_lock(self.lock_path)
            if info and int(info.get("pid", -1)) == os.getpid():
                self.lock_path.unlink()
        except Exception:
            pass

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.release()
        return False


def file_lock(target, **kw):
    return FileLock(target, **kw)


def atomic_save(path, obj, indent=1):
    """唯一临时文件 + fsync + os.replace：不抢 .tmp，不留半截文件。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("%s.%d.%s.tmp" % (path.name, os.getpid(), secrets.token_hex(4)))
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=False, indent=indent)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        os.replace(tmp, path)
    finally:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass


def bump_rev(st):
    """每次落盘 rev + 1。"""
    st["rev"] = int(st.get("rev", 0) or 0) + 1
    return st["rev"]
