
<!DOCTYPE html>
<html >
  <head>
    <title>Preview</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    
  
    <link rel="stylesheet" href="/static/dist/css/6874.9941d0c72825db04.css" />
<link rel="stylesheet" href="/static/dist/css/previewer_theme.a6c913ed3c69a638.css" />
  
  
  </head>

  <body>
    


<div class="ui container">
    <div class="ui grid column">
        <div class="column">
            <h1>BioCortexAI - Complete Scientific Documentation</h1>
<p><strong>Version:</strong> 2.0-beta<br>
<strong>Date:</strong> January 2026<br>
<strong>Authors:</strong> Michal Seidl, OpenTechLab Jablonec nad Nisou s.r.o., Czech Republic<br>
<strong>License:</strong> CC BY-NC 4.0</p>


<h2>Table of Contents</h2>
<ol>
<li><a href="#1-introduction-and-motivation">Introduction and Motivation</a></li>
<li><a href="#2-system-architecture">System Architecture</a></li>
<li><a href="#3-encoder-only-transformer">Encoder-Only Transformer</a></li>
<li><a href="#4-plantnet---biologically-inspired-modulation-network">PlantNet - Biologically Inspired Modulation Network</a></li>
<li><a href="#5-digital-mirror---phenomenological-reflection">Digital Mirror - Phenomenological Reflection</a></li>
<li><a href="#6-cognitive-memory---persistent-memory-system">Cognitive Memory - Persistent Memory System</a></li>
<li><a href="#7-mathematical-framework">Mathematical Framework</a></li>
<li><a href="#8-implementation-details">Implementation Details</a></li>
<li><a href="#9-component-integration">Component Integration</a></li>
<li><a href="#10-experimental-results">Experimental Results</a></li>
<li><a href="#11-conclusion-and-future-work">Conclusion and Future Work</a></li>
<li><a href="#12-references">References</a></li>
</ol>


<h2>1. Introduction and Motivation</h2>
<h3>1.1 Context and Project Goals</h3>
<p>BioCortexAI presents a hybrid framework for stateful language models, combining standard Transformer architecture with biologically inspired modules. The project was created to overcome fundamental limitations of current LLMs:</p>
<ol>
<li><strong>Absence of internal state</strong>: Traditional LLMs lack persistent &quot;mood&quot; or long-term memory across conversations.</li>
<li><strong>Missing self-perception</strong>: Models do not reflect on how their outputs affect others.</li>
<li><strong>Static nature</strong>: Parameters do not change during inference, model does not adapt to user.</li>
</ol>
<h3>1.2 Key Contributions</h3>
<p>BioCortexAI introduces three key innovations:</p>
<table>

<tbody><tr>
  <th>Component</th>
  <th>Biological Inspiration</th>
  <th>Function</th>
</tr>

</tbody><tbody>
<tr>
  <td><strong>PlantNet</strong></td>
  <td>Plant hormonal system</td>
  <td>Dynamic modulation of attention and generation</td>
</tr>
<tr>
  <td><strong>Digital Mirror</strong></td>
  <td>Theory of Mind</td>
  <td>Anticipation of user reactions, learning from prediction error</td>
</tr>
<tr>
  <td><strong>Cognitive Memory</strong></td>
  <td>Hippocampus-neocortex consolidation</td>
  <td>Two-layer persistent memory (STM/LTM)</td>
</tr>
</tbody>
</table>
<h3>1.3 Theoretical Framework</h3>
<p>The project builds on several theoretical foundations:</p>
<ul>
<li><strong>Phenomenology of consciousness</strong> (Husserl, Merleau-Ponty): Subjectivity and perspective</li>
<li><strong>Predictive coding</strong> (Karl Friston): Minimization of prediction error</li>
<li><strong>Atkinson-Shiffrin memory model</strong>: Separation of short-term and long-term memory</li>
<li><strong>Diffusion processes in neural networks</strong>: Activation spreading and homeostasis</li>
</ul>


<h2>2. System Architecture</h2>
<h3>2.1 Architecture Overview</h3>
<pre><code>┌─────────────────────────────────────────────────────────────────────────────┐
│                              BioCortexAI                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                      MAIN GENERATION LOOP                             │   │
│  │                                                                       │   │
│  │  Input → Tokenizer → Embedding → [Transformer Blocks] → Logits → Output│  │
│  │                              ↑                                        │   │
│  │                       PlantNet Hormones                               │   │
│  │                       (dopamine, serotonin, cortisol, oxytocin)       │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                              ↕                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                    🪞 MIRROR PREDICTION LOOP                          │   │
│  │                                                                       │   │
│  │  Response → Deictic Swap → User Prediction → Comparison → Learning   │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                              ↕                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                    COGNITIVE MEMORY                                   │   │
│  │                                                                       │   │
│  │  ┌─────────────────┐              ┌─────────────────┐                │   │
│  │  │   LTM (64D)     │◄────────────►│   STM (16D)     │                │   │
│  │  │   half-life ~1yr│  consolidation│   half-life ~wks│               │   │
│  │  └─────────────────┘              └─────────────────┘                │   │
│  │          ↕                                ↕                           │   │
│  │  ┌─────────────────┐              ┌─────────────────┐                │   │
│  │  │  3D Terrain LTM │              │  3D Terrain STM │                │   │
│  │  │  (diffusion)    │              │  (fast diffusion)│               │   │
│  │  └─────────────────┘              └─────────────────┘                │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
</code></pre>
<h3>2.2 Data Flow</h3>
<ol>
<li><strong>Input</strong>: User text is tokenized using SentencePiece</li>
<li><strong>Embedding</strong>: Tokens are converted to vectors of dimension <code>d_model</code> (256)</li>
<li><strong>Transformer</strong>: 8 layers with RoPE positional encoding and SwiGLU activation</li>
<li><strong>PlantNet modulation</strong>: Hormones influence attention mechanism</li>
<li><strong>Cognitive Memory</strong>: Top 30% of layers receive memory context</li>
<li><strong>Generation</strong>: Autoregressive sampling with temperature sampling</li>
<li><strong>Mirror loop</strong>: After generation, user response is predicted</li>
</ol>
<h3>2.3 Model Configuration</h3>
<pre><code class="language-python"># Base parameters (from config.py)
embedding_dim = 256      # Hidden states dimension
n_layers = 8             # Number of transformer layers
n_heads = 8              # Number of attention heads
n_kv_heads = 4           # Number of KV heads (GQA)
ff_dim_multiplier = 2.666  # FFN multiplier
dropout = 0.1            # Dropout rate
</code></pre>


<h2>3. Encoder-Only Transformer</h2>
<h3>3.1 Transformer Architecture</h3>
<p>BioCortexAI uses a <strong>decoder-only</strong> architecture (not encoder-only as the name suggests - this is a historical project name). The architecture is based on modern practices:</p>
<h4>3.1.1 Rotary Position Embedding (RoPE)</h4>
<p>Instead of absolute positional encoding, we use rotary embeddings:</p>
<pre><code class="language-python">class RotaryEmbedding(nn.Module):
    def __init__(self, dim, base=10000):
        inv_freq = 1.0 / (base ** (torch.arange(0, dim, 2).float() / dim))
        self.register_buffer(&quot;inv_freq&quot;, inv_freq)
</code></pre>
<p><strong>Mathematical description:</strong></p>
<p>For position $m$ and dimension $d$:
$$\theta_i = 10000^{-2i/d}$$</p>
<p>Query/key vector rotation:
$$\text{RoPE}(x_m, m) = x_m \cdot \cos(m\theta) + \text{rotate}(x_m) \cdot \sin(m\theta)$$</p>
<h4>3.1.2 Grouped-Query Attention (GQA)</h4>
<p>We use GQA with ratio <code>n_heads : n_kv_heads = 8 : 4</code>:</p>
<pre><code class="language-python">class Attention(nn.Module):
    def __init__(self, dim, n_heads, n_kv_heads, dropout):
        self.n_heads = n_heads        # 8 query heads
        self.n_kv_heads = n_kv_heads  # 4 KV heads (shared)
        self.head_dim = dim // n_heads
        self.n_rep = n_heads // n_kv_heads  # 2 (repetition factor)
</code></pre>
<h4>3.1.3 SwiGLU Activation</h4>
<p>Feed-forward network uses SwiGLU instead of ReLU:</p>
<p>$$\text{SwiGLU}(x) = \text{Swish}(xW_1) \otimes xW_2$$</p>
<p>where $\text{Swish}(x) = x \cdot \sigma(x)$.</p>
<pre><code class="language-python">class SwiGLU(nn.Module):
    def forward(self, x, emotion_film=None, emotions=None):
        gate = F.silu(self.w1(x))     # Swish activation
        x = gate * self.w2(x)          # Gating
        x = self.w3(x)
        
        # FiLM modulation with emotions (if available)
        if emotion_film is not None and emotions is not None:
            x = emotion_film(x, emotions)
        
        return self.drop(x)
</code></pre>
<h3>3.2 Transformer Block with Cognitive Memory</h3>
<pre><code class="language-python">class TransformerBlock(nn.Module):
    &quot;&quot;&quot;
    According to plan (section 3):
        Y = X + SA(LN(X))
        M = MemAttn(LN(Y))           # only in upper layers
        Y' = Y + g ⊙ W_m M
        X_out = Y' + MLP(LN(Y'))
    &quot;&quot;&quot;
    
    def forward(self, x, rope, causal_mask, padding_mask, 
                global_hormones=None, memory_state=None):
        # 1. Self-Attention (input semantics)
        y = x + self.attention(self.ln1(x), rope, causal_mask, 
                               padding_mask, global_hormones)
        
        # 2. Memory Attention (only if memory is active)
        if self.use_memory and self.memory_block is not None:
            y, emotions, gate = self.memory_block(
                self.ln_memory(y), memory_state
            )
        
        # 3. Feed-Forward with optional FiLM modulation
        out = y + self.ffn(self.ln2(y), self.emotion_film, emotions)
        
        return out
</code></pre>
<h3>3.3 Hormonal Attention Modulation</h3>
<p>PlantNet hormones influence the attention mechanism:</p>
<pre><code class="language-python">def forward(self, x, rope, causal_mask, padding_mask, global_hormones=None):
    # ... standard attention computation ...
    
    # Hormonal modulation of V vectors
    if global_hormones is not None:
        dopamine_scale = global_hormones.get('dopamin', 1.0)
        v = v * dopamine_scale  # Dopamine scales values
    
    # ... rest of attention ...
</code></pre>
<p><strong>Interpretation:</strong></p>
<ul>
<li><strong>Dopamine</strong> (&gt; 1.0): Amplifies attention on relevant tokens</li>
<li><strong>Serotonin, Oxytocin</strong>: Amplify residuals (social openness)</li>
<li><strong>Cortisol</strong>: Dampens residuals (stress → caution)</li>
</ul>


<h2>4. PlantNet - Biologically Inspired Modulation Network</h2>
<h3>4.1 Concept and Inspiration</h3>
<p>PlantNet is a modulation network inspired by plant hormonal systems. Unlike animal nervous systems, plants use slow chemical signals for behavior coordination.</p>
<p><strong>Key properties:</strong></p>
<ul>
<li>Distributed network of cells (9×11 grid)</li>
<li>Four hormone types analogous to neurotransmitters</li>
<li>Asymmetric homeostasis</li>
<li>Associative short-term memory</li>
</ul>
<h3>4.2 Hormonal System</h3>
<table>

<tbody><tr>
  <th>Hormone</th>
  <th>Range</th>
  <th>Biological Analogy</th>
  <th>Effect in Model</th>
</tr>

</tbody><tbody>
<tr>
  <td><strong>Dopamine</strong></td>
  <td>[0.5, 1.5]</td>
  <td>Motivation, reward</td>
  <td>Scales attention V-vectors</td>
</tr>
<tr>
  <td><strong>Serotonin</strong></td>
  <td>[0.5, 1.5]</td>
  <td>Mood, stability</td>
  <td>Amplifies positive residuals</td>
</tr>
<tr>
  <td><strong>Cortisol</strong></td>
  <td>[0.5, 1.5]</td>
  <td>Stress, vigilance</td>
  <td>Dampens residuals (caution)</td>
</tr>
<tr>
  <td><strong>Oxytocin</strong></td>
  <td>[0.5, 1.5]</td>
  <td>Social bonds</td>
  <td>Amplifies social signals</td>
</tr>
</tbody>
</table>
<h3>4.3 Cell Types</h3>
<pre><code class="language-python">class PlantCell:
    &quot;&quot;&quot;Base cell with hormonal system.&quot;&quot;&quot;
    HORMONE_RANGE = (0.5, 1.5)
    
class SensorCell(PlantCell):
    &quot;&quot;&quot;More sensitive to input signals.&quot;&quot;&quot;
    # entropy_sensitivity *= 1.5
    # sentiment_sensitivity *= 1.5
    
class MemoryCell(PlantCell):
    &quot;&quot;&quot;Larger associative memory.&quot;&quot;&quot;
    # max_size = 500 (vs 200)
    # decay_rate = 0.00015 (vs 0.0002)
    
class StructuralCell(PlantCell):
    &quot;&quot;&quot;Stabilizes network, slower reactions.&quot;&quot;&quot;
    # all sensitivities *= 0.5
</code></pre>
<h3>4.4 Cell Dynamics</h3>
<h4>4.4.1 Input Signals</h4>
<p>Each cell receives four inputs:</p>
<ol>
<li><p><strong>Entropy</strong> ($H$): Uncertainty in next token prediction
$$H = -\sum_i p_i \log p_i$$</p>
</li>
<li><p><strong>Latent deviation</strong> ($\delta$): Change in hidden states
$$\delta = 1 - \cos(h_t, h_{t-1})$$</p>
</li>
<li><p><strong>Sentiment</strong> ($s$): Input sentiment score [-1, 1]</p>
</li>
<li><p><strong>Context vector</strong> ($\mathbf{c}$): Average of hidden states</p>
</li>
</ol>
<h4>4.4.2 Update Rules</h4>
<pre><code class="language-python">def step(self, entropy, latent_dev, sentiment, context_vector, 
         neighbor_signal, global_signal):
    
    # Entropy effect modulated by cortisol
    entropy_effect = entropy * (self.hormones[&quot;cortisol&quot;] * 0.5)
    
    delta = {
        &quot;dopamine&quot;:  sens[&quot;latent_dev&quot;] * (0.015 * latent_dev)
                   + sens[&quot;memory&quot;] * (0.020 * memory_signal)
                   + sens[&quot;sentiment&quot;] * (0.020 * sentiment)
                   - (0.010 * entropy_effect),
        
        &quot;serotonin&quot;: sens[&quot;sentiment&quot;] * (0.015 * sentiment)
                   - (0.008 * entropy_effect)
                   - (0.008 * latent_dev),
        
        &quot;cortisol&quot;: sens[&quot;entropy&quot;] * (0.004 * entropy_effect)
                  - sens[&quot;sentiment&quot;] * (0.030 * sentiment),
        
        &quot;oxytocin&quot;: sens[&quot;memory&quot;] * (0.015 * memory_signal)
                  + sens[&quot;sentiment&quot;] * (0.010 * sentiment)
                  + (0.005 * (1 - latent_dev))
    }
</code></pre>
<h4>4.4.3 Homeostasis</h4>
<p>Asymmetric homeostasis ensures return to equilibrium:</p>
<p>$$h_t = h_{t-1} + \alpha \cdot \begin{cases} 1.5 \cdot (h_{eq} - h_{t-1}) &amp; \text{if } h_{eq} &gt; h_{t-1} \ 0.5 \cdot (h_{eq} - h_{t-1}) &amp; \text{otherwise} \end{cases}$$</p>
<p><strong>Interpretation:</strong> Negative states (&lt; equilibrium) return to normal faster than positive ones.</p>
<h3>4.5 Distributed Network</h3>
<pre><code class="language-python">class DistributedPlantNetwork:
    def __init__(self, width, height, tissue_map):
        self.cells = [[CellType(personality) for ...] for ...]
        self._initialize_connectivity()
    
    def step(self, entropy, latent_dev, sentiment, context_vector):
        global_state = self.global_hormone_state()
        
        for cell in all_cells:
            # Neighbor average weighted by connectivity
            neighbor_avg = weighted_average(neighbors)
            cell.step(entropy, latent_dev, sentiment, 
                      context_vector, neighbor_avg, global_state)
</code></pre>
<p><strong>Tissue Map (9×11):</strong></p>
<pre><code>[Sensor]  [Sensor]  [Structural] [Structural] [Memory] [Memory] [Memory] [Structural] [Structural] [Sensor]  [Sensor]
   ...        ...        ...          ...        ...      ...      ...        ...          ...        ...        ...
</code></pre>
<h3>4.6 Associative Memory</h3>
<p>Each cell has its own associative memory:</p>
<pre><code class="language-python">class AssociativeMemory:
    def add(self, embedding, reaction, hormones, weight=1.0):
        &quot;&quot;&quot;Adds memory with weight.&quot;&quot;&quot;
        
    def retrieve_signal(self, query_embedding):
        &quot;&quot;&quot;Returns rarity signal - how novel is current situation.&quot;&quot;&quot;
        sims = [cosine_sim(query, mem) * weight * exp(-decay * age) 
                for mem in self.memory]
        return max(rarity_scores)
</code></pre>
<h3>4.7 Mathematical Description of PlantNet</h3>
<h4>4.7.1 Notation</h4>
<table>

<tbody><tr>
  <th>Symbol</th>
  <th>Meaning</th>
</tr>

</tbody><tbody>
<tr>
  <td>$\mathbf{h}^{(x,y)} \in \mathbb{R}^4$</td>
  <td>Hormonal state of cell at position $(x,y)$</td>
</tr>
<tr>
  <td>$\mathbf{h}_{eq}^{(x,y)} \in \mathbb{R}^4$</td>
  <td>Equilibrium (resting state)</td>
</tr>
<tr>
  <td>$H$</td>
  <td>Model output entropy</td>
</tr>
<tr>
  <td>$\delta$</td>
  <td>Latent deviation (hidden state change)</td>
</tr>
<tr>
  <td>$s$</td>
  <td>Input sentiment score $\in [-1, 1]$</td>
</tr>
<tr>
  <td>$\mathbf{c} \in \mathbb{R}^D$</td>
  <td>Context vector</td>
</tr>
<tr>
  <td>$\alpha$</td>
  <td>Homeostasis rate</td>
</tr>
<tr>
  <td>$\mathcal{N}(x,y)$</td>
  <td>Set of neighbors of cell $(x,y)$</td>
</tr>
</tbody>
</table>
<h4>4.7.2 Input Signals</h4>
<p><strong>Entropy</strong> (prediction uncertainty):
$$H = -\sum_{i=1}^{|V|} p_i \log p_i$$</p>
<p>where $p_i$ is the probability of $i$-th token from logits.</p>
<p><strong>Latent deviation</strong> (representation change):
$$\delta_t = 1 - \frac{\mathbf{h}<em>t \cdot \mathbf{h}</em>{t-1}}{|\mathbf{h}<em>t| |\mathbf{h}</em>{t-1}|}$$</p>
<p>where $\mathbf{h}_t$ is the average hidden state at time $t$.</p>
<p><strong>Memory signal</strong> (rarity):
$$m = \max_j \left( (1 - \text{sim}(\mathbf{c}, \mathbf{e}_j)) \cdot w_j \cdot e^{-\lambda_m (t - t_j)} \right)$$</p>
<p>where $\mathbf{e}_j$ is the embedding of $j$-th memory.</p>
<blockquote>
<p><strong>⚠️ Important Note: Calibration to Model Best Loss</strong></p>
<p>PlantNet's hormonal state is derived from the model's internal parameters - primarily from <strong>entropy</strong> (uncertainty during token generation) and <strong>latent deviation</strong> (changes in representations). These signals are directly dependent on the quality of the trained model.</p>
<p>The <strong>best loss</strong> of the base model (lowest achieved loss during training) determines the average state values of these parameters:</p>
<p>| Model Quality | Average Entropy $\bar{H}$ | Average Deviation $\bar{\delta}$ | Consequence for PlantNet |
|---------------|---------------------------|----------------------------------|--------------------------|
| Well-trained (low loss) | Low (~2-4 nats) | Lower (more stable representations) | Calmer hormones, smaller fluctuations |
| Poorly trained (high loss) | High (~5-8+ nats) | Higher (unstable representations) | Higher cortisol, larger oscillations |</p>
<p><strong>Practical consequence:</strong> The $\gamma$ coefficients in hormonal equations were calibrated for a model with best loss ~3.5. For models with significantly different loss, coefficients need to be rescaled to keep hormonal dynamics in reasonable range:</p>
<p>$$\gamma'<em>{k,H} = \gamma</em>{k,H} \cdot \frac{\bar{H}<em>{ref}}{\bar{H}</em>{model}}$$</p>
<p>where $\bar{H}<em>{ref}$ is reference entropy (typically 3.5-4.0 nats) and $\bar{H}</em>{model}$ is average entropy of current model.</p>
</blockquote>
<h4>4.7.3 Hormonal Dynamics</h4>
<p>For each cell $(x,y)$ and hormone $k \in {D, S, K, O}$ (dopamine, serotonin, cortisol, oxytocin):</p>
<p><strong>Delta update:</strong>
$$\Delta h_k = \sum_{i \in \text{inputs}} \gamma_{k,i} \cdot \sigma_i \cdot f_i(\text{input})$$</p>
<p>Specifically:
$$\Delta h_D = \gamma_D^\delta \cdot \sigma_\delta \cdot \delta + \gamma_D^m \cdot \sigma_m \cdot m + \gamma_D^s \cdot \sigma_s \cdot s - \gamma_D^H \cdot H \cdot h_K$$</p>
<p>$$\Delta h_S = \gamma_S^s \cdot \sigma_s \cdot s - \gamma_S^H \cdot H \cdot h_K - \gamma_S^\delta \cdot \delta$$</p>
<p>$$\Delta h_K = \gamma_K^H \cdot \sigma_H \cdot H \cdot h_K - \gamma_K^s \cdot \sigma_s \cdot s$$</p>
<p>$$\Delta h_O = \gamma_O^m \cdot \sigma_m \cdot m + \gamma_O^s \cdot \sigma_s \cdot s + \gamma_O^\delta \cdot (1 - \delta)$$</p>
<p>where:</p>
<ul>
<li>$\gamma$ are base coefficients (see table)</li>
<li>$\sigma$ are cell sensitivities (depend on type and personality)</li>
<li>$h_K$ is current cortisol value (modulates entropy effect)</li>
</ul>
<p><strong>Coefficient table:</strong></p>
<table>

<tbody><tr>
  <th>Coefficient</th>
  <th>Value</th>
  <th>Description</th>
</tr>

</tbody><tbody>
<tr>
  <td>$\gamma_D^\delta$</td>
  <td>0.015</td>
  <td>Dopamine ← latent deviation</td>
</tr>
<tr>
  <td>$\gamma_D^m$</td>
  <td>0.020</td>
  <td>Dopamine ← memory signal</td>
</tr>
<tr>
  <td>$\gamma_D^s$</td>
  <td>0.020</td>
  <td>Dopamine ← sentiment</td>
</tr>
<tr>
  <td>$\gamma_D^H$</td>
  <td>0.010</td>
  <td>Dopamine ← entropy (negative)</td>
</tr>
<tr>
  <td>$\gamma_S^s$</td>
  <td>0.015</td>
  <td>Serotonin ← sentiment</td>
</tr>
<tr>
  <td>$\gamma_S^H$</td>
  <td>0.008</td>
  <td>Serotonin ← entropy (negative)</td>
</tr>
<tr>
  <td>$\gamma_K^H$</td>
  <td>0.004</td>
  <td>Cortisol ← entropy</td>
</tr>
<tr>
  <td>$\gamma_K^s$</td>
  <td>0.030</td>
  <td>Cortisol ← sentiment (negative)</td>
</tr>
<tr>
  <td>$\gamma_O^m$</td>
  <td>0.015</td>
  <td>Oxytocin ← memory signal</td>
</tr>
<tr>
  <td>$\gamma_O^s$</td>
  <td>0.010</td>
  <td>Oxytocin ← sentiment</td>
</tr>
</tbody>
</table>
<h4>4.7.4 Network Diffusion</h4>
<p>Hormones spread between neighboring cells:</p>
<p>$$h_k^{(x,y)} \leftarrow h_k^{(x,y)} + \lambda_{local} \cdot \left( \bar{h}<em>k^{\mathcal{N}} - h_k^{(x,y)} \right) + \lambda</em>{global} \cdot \left( \bar{h}_k^{global} - h_k^{(x,y)} \right)$$</p>
<p>where:
$$\bar{h}<em>k^{\mathcal{N}} = \frac{\sum</em>{(x',y') \in \mathcal{N}(x,y)} w_{(x,y) \to (x',y')} \cdot h_k^{(x',y')}}{\sum_{(x',y') \in \mathcal{N}(x,y)} w_{(x,y) \to (x',y')}}$$</p>
<p>$$\bar{h}<em>k^{global} = \frac{1}{W \times H} \sum</em>{x,y} h_k^{(x,y)}$$</p>
<p><strong>Typical values:</strong></p>
<ul>
<li>$\lambda_{local} = 0.2$</li>
<li>$\lambda_{global} = 0.05$</li>
</ul>
<h4>4.7.5 Asymmetric Homeostasis</h4>
<p>Homeostasis returns hormones to equilibrium with asymmetric coefficient:</p>
<p>$$h_k \leftarrow h_k + \alpha \cdot \begin{cases}
\beta^+ \cdot (h_{eq,k} - h_k) &amp; \text{if } h_{eq,k} &gt; h_k \
\beta^- \cdot (h_{eq,k} - h_k) &amp; \text{if } h_{eq,k} \leq h_k
\end{cases}$$</p>
<p>where typically $\beta^+ = 1.5$, $\beta^- = 0.5$.</p>
<p><strong>Interpretation:</strong> Negative states (below equilibrium) return to normal 3× faster than positive states.</p>
<h4>4.7.6 Equilibrium Drift (Personality Plasticity)</h4>
<p>Equilibrium slowly adapts to current state:</p>
<p>$$h_{eq,k} \leftarrow h_{eq,k} + \epsilon \cdot (h_k - h_{eq,k})$$</p>
<p>where $\epsilon \approx 10^{-4}$ ensures very slow personality adaptation.</p>
<h4>4.7.7 Cell Connectivity</h4>
<p>Connection weights between cells change dynamically:</p>
<p>$$w_{(x,y) \to (x',y')} \leftarrow w + \eta \cdot (h_O - 1 - (h_K - 1)) \cdot w \cdot (1 - w)$$</p>
<p>where:</p>
<ul>
<li>Oxytocin ($h_O &gt; 1$) strengthens connections</li>
<li>Cortisol ($h_K &gt; 1$) weakens connections</li>
<li>Factor $w(1-w)$ ensures changes are largest for middle values</li>
</ul>
<h4>4.7.8 Saturation (Clipping)</h4>
<p>All hormones are limited to range:</p>
<p>$$h_k \leftarrow \text{clip}(h_k, h_{min}, h_{max})$$</p>
<p>where $h_{min} = 0.5$, $h_{max} = 1.5$, and neutral value is $1.0$.</p>
<h4>4.7.9 Transformer Modulation</h4>
<p>Global hormonal state influences attention:</p>
<p><strong>V-vector scaling (dopamine):</strong>
$$\mathbf{v}' = \bar{h}_D \cdot \mathbf{v}$$</p>
<p><strong>Residual scaling (serotonin, cortisol):</strong>
$$\mathbf{x}_{out} = \mathbf{x} + \frac{\bar{h}_S + \bar{h}_O}{2 \cdot \bar{h}_K} \cdot \text{Attn}(\mathbf{x})$$</p>
<p><strong>Interpretation:</strong></p>
<ul>
<li>$\bar{h}_D &gt; 1$: Amplifies relevant information (higher &quot;drive&quot;)</li>
<li>$\bar{h}_S, \bar{h}_O &gt; 1$: Amplifies residuals (openness)</li>
<li>$\bar{h}_K &gt; 1$: Dampens residuals (caution, stress)</li>
</ul>
<h4>4.7.10 Complete Update Step</h4>
<p>For each interaction:</p>
<pre><code>1. Compute inputs: H, δ, s, c
2. For each cell (x,y):
   a. Compute memory signal m
   b. Compute Δh for all hormones
   c. Apply Δh: h ← h + Δh
   d. Apply network diffusion
   e. Apply homeostasis
   f. Apply equilibrium drift
   g. Update connectivity
   h. Saturate values
3. Aggregate global state: h̄ = mean(h)
4. Modulate Transformer parameters
</code></pre>


<h2>5. Digital Mirror - Phenomenological Reflection</h2>
<h3>5.1 Theoretical Foundation</h3>
<p>Digital Mirror implements the concept of <strong>phenomenological reflection</strong> - the model &quot;sees itself&quot; from the perspective of the other side.</p>
<p><strong>Formal definition:</strong>
$$f(O_t; u, C, \lambda) \rightarrow R_t$$</p>
<p>where:</p>
<ul>
<li>$O_t$: Model output at time $t$</li>
<li>$u$: Observer profile</li>
<li>$C$: Context</li>
<li>$\lambda$: Transformation parameters (deixis, style)</li>
<li>$R_t$: Reflected output</li>
</ul>
<h3>5.2 Pipeline Components</h3>
<table>

<tbody><tr>
  <th>Component</th>
  <th>Function</th>
  <th>Description</th>
</tr>

</tbody><tbody>
<tr>
  <td><strong>Φ</strong></td>
  <td><code>analyze_surface()</code></td>
  <td>Extraction of text surface features</td>
</tr>
<tr>
  <td><strong>P_u</strong></td>
  <td><code>project_perception()</code></td>
  <td>Projection into perceptual space</td>
</tr>
<tr>
  <td><strong>M_λ</strong></td>
  <td><code>apply_style()</code>, <code>deictic_swap()</code></td>
  <td>Mirror transformation</td>
</tr>
<tr>
  <td><strong>h</strong></td>
  <td><code>create_human_description()</code></td>
  <td>Output renderer</td>
</tr>
</tbody>
</table>
<h3>5.3 Prediction Loop</h3>
<pre><code>1. Model generates response R
2. Deictic swap: R' = swap(R)     # I ↔ YOU
3. Model generates: &quot;What do I think the user will respond?&quot;
4. Store expectation vectors E
5. Display R to user
6. User responds A
7. Comparison: error = ||E - encode(A)||
8. Modulate PlantNet: hormones += f(error)
</code></pre>
<h3>5.4 Deictic Swap</h3>
<h4>5.4.1 Text Swap</h4>
<pre><code class="language-python">PRONOUNS_I = {&quot;I&quot;, &quot;me&quot;, &quot;my&quot;, &quot;mine&quot;, &quot;myself&quot;, ...}
PRONOUNS_YOU = {&quot;you&quot;, &quot;your&quot;, &quot;yours&quot;, &quot;yourself&quot;, ...}

def deictic_swap(text: str, lam_deixis: float) -&gt; str:
    &quot;&quot;&quot;
    Soft deictic swap with parameter λ ∈ [0,1].
    λ = 0: no change
    λ = 1: swap all pronouns
    &quot;&quot;&quot;
</code></pre>
<h4>5.4.2 Embedding-space Swap</h4>
<p>More sophisticated approach transforms directly in vector space:</p>
<pre><code class="language-python"># Derive swap vector from contrastive pairs
DEIXIS_PAIRS = [
    (&quot;I am here.&quot;, &quot;You are here.&quot;),
    (&quot;I am doing well.&quot;, &quot;You are doing well.&quot;),
    ...
]

def derive_swap_vector(model, tokenizer, pairs):
    &quot;&quot;&quot;
    Swap vector = mean(embed(&quot;YOU&quot;) - embed(&quot;I&quot;))
    &quot;&quot;&quot;
    differences = []
    for self_text, other_text in pairs:
        h_self = model.encode(self_text)
        h_other = model.encode(other_text)
        differences.append(h_other - h_self)
    
    return normalize(mean(differences))
</code></pre>
<p><strong>Hidden states transformation:</strong>
$$h' = h + \lambda \cdot \mathbf{v}_{swap}$$</p>
<h3>5.5 Surface Analysis (Φ)</h3>
<pre><code class="language-python">def analyze_surface(surface: SurfaceOutput) -&gt; SurfaceFeatures:
    &quot;&quot;&quot;
    Extracts:
    - avg_sentence_len: average sentence length
    - type_token_ratio: lexical diversity
    - long_word_ratio: proportion of long words
    - politeness_hits: politeness expressions
    - hedging_hits: hedging (&quot;maybe&quot;, &quot;perhaps&quot;)
    - emphasis_hits: emphasis (&quot;definitely&quot;, &quot;!&quot;)
    - entropy_proxy: entropy from logits
    &quot;&quot;&quot;
</code></pre>
<h3>5.6 Perceptual Projection (P_u)</h3>
<pre><code class="language-python">def project_perception(features, profile) -&gt; PerceptualVector:
    &quot;&quot;&quot;
    Projection into 3D perceptual space:
    - formality ∈ [-1, 1]
    - warmth ∈ [-1, 1]  
    - assertiveness ∈ [-1, 1]
    &quot;&quot;&quot;
    formality = tanh(Σ w_form[i] * features[i])
    warmth = tanh(Σ w_warm[i] * features[i])
    assertiveness = tanh(Σ w_assert[i] * features[i])
</code></pre>
<h3>5.7 SELF/WORLD/META Analysis</h3>
<pre><code class="language-python">def analyze_self_world(text) -&gt; Dict[str, float]:
    &quot;&quot;&quot;
    Sentence classification by focus:
    - SELF: sentences with &quot;I&quot;, &quot;me&quot;
    - OTHER: sentences with &quot;you&quot;
    - WORLD: sentences about the world
    - META: introspective (&quot;I think&quot;, &quot;I feel&quot;)
    
    Returns:
        Distribution {SELF: 0.4, OTHER: 0.3, WORLD: 0.2, META: 0.1}
    &quot;&quot;&quot;
</code></pre>
<h3>5.8 Prediction Error and Learning</h3>
<pre><code class="language-python">def compute_prediction_error(expected, actual) -&gt; PredictionResult:
    &quot;&quot;&quot;
    Compares expected and actual user response.
    &quot;&quot;&quot;
    # Cosine similarity of average vectors
    similarity = cosine_similarity(expected.mean(), actual.mean())
    error = 1.0 - similarity
    
    # Determine prediction quality
    if error &lt; THRESHOLD_LOW:    # &lt; 0.25
        quality = &quot;good&quot;
        hormones = {&quot;serotonin&quot;: +0.03, &quot;oxytocin&quot;: +0.04}
    elif error &gt; THRESHOLD_HIGH:  # &gt; 0.60
        quality = &quot;bad&quot;
        hormones = {&quot;cortisol&quot;: +0.035, &quot;dopamine&quot;: +0.025}
    else:
        quality = &quot;neutral&quot;
        hormones = {}
    
    return PredictionResult(error, similarity, hormones, quality)
</code></pre>


<h2>6. Cognitive Memory - Persistent Memory System</h2>
<h3>6.1 Inspiration and Concept</h3>
<p>Cognitive Memory is a two-layer persistent memory system inspired by biological memory:</p>
<ul>
<li><strong>Hippocampus → STM</strong>: Fast encoding, limited capacity</li>
<li><strong>Neocortex → LTM</strong>: Slow consolidation, long-term retention</li>
</ul>
<p><strong>&quot;Memory foam&quot; analogy:</strong></p>
<blockquote>
<p>I imagine persistent memory as a deformable 2D surface. Each LLM activity &quot;deforms&quot; the surface and creates traces. The deformation behaves like memory foam - very slowly returning to its original state.</p>
</blockquote>
<h3>6.2 Data Structure</h3>
<h4>6.2.1 Memory Centers (Kernel-Poles)</h4>
<p>Each center contains:</p>
<table>

<tbody><tr>
  <th>Component</th>
  <th>Dimension</th>
  <th>Description</th>
</tr>

</tbody><tbody>
<tr>
  <td>$\mathbf{K}$</td>
  <td>$\mathbb{R}^{64}$ (LTM) / $\mathbb{R}^{16}$ (STM)</td>
  <td>Normalized key</td>
</tr>
<tr>
  <td>$\mathbf{V}$</td>
  <td>$\mathbb{R}^{128}$</td>
  <td>Value (what to recall)</td>
</tr>
<tr>
  <td>$h$</td>
  <td>$\mathbb{R}^+$</td>
  <td>Intensity/depth of trace</td>
</tr>
<tr>
  <td>$\mathbf{e}$</td>
  <td>$\mathbb{R}^4$</td>
  <td>Emotion vector (hormones)</td>
</tr>
<tr>
  <td>$u$</td>
  <td>$\mathbb{Z}^+$</td>
  <td>Usage counter</td>
</tr>
<tr>
  <td>$a$</td>
  <td>$\mathbb{Z}^+$</td>
  <td>Center age</td>
</tr>
</tbody>
</table>
<h4>6.2.2 3D Terrain</h4>
<pre><code>Resolution: 48 × 48 × 48 voxels
H³ ∈ R^(48×48×48)       # Intensity (GS/&quot;foam&quot;)
E³ ∈ R^(48×48×48×4)     # Emotion trace (4 hormones)
</code></pre>
<h3>6.3 Coefficients for Annual Operation</h3>
<h4>6.3.1 LTM (64D) - half-life ~1 year</h4>
<pre><code class="language-python"># At 50 interactions/day: 1 year = 18250 steps
# λ = 1 - 2^(-1/τ) where τ = 18250

ltm_leak = 3.8e-5           # λ_64 - extremely slow leak
ltm_leak_emotion = 5e-5     # λ_64^E
ltm_leak_value = 3e-5       # λ_64^V

ltm_alpha_value = 0.03      # α_V - value update rate
ltm_alpha_emotion = 0.01    # α_E - emotion update rate
ltm_sigma_read = 0.5        # σ for RBF reading
</code></pre>
<h4>6.3.2 STM (16D) - half-life days-weeks</h4>
<pre><code class="language-python">stm_leak = 5e-3             # λ_stm - faster leak
stm_alpha_value = 0.1       # α_V^s - faster update
stm_sigma_read = 0.4
</code></pre>
<h4>6.3.3 3D Terrain</h4>
<pre><code class="language-python">terrain_ltm_lambda = 5e-5   # λ_3 - leak
terrain_ltm_alpha_h = 0.002 # α_H - intensity diffusion
terrain_ltm_alpha_e = 0.001 # α_E - emotion diffusion
</code></pre>


<h2>7. Mathematical Framework</h2>
<h3>7.1 Notation</h3>
<table>

<tbody><tr>
  <th>Symbol</th>
  <th>Meaning</th>
</tr>

</tbody><tbody>
<tr>
  <td>$B$</td>
  <td>Batch size</td>
</tr>
<tr>
  <td>$T$</td>
  <td>Sequence length</td>
</tr>
<tr>
  <td>$D$</td>
  <td>Model dimension (<code>d_model = 256</code>)</td>
</tr>
<tr>
  <td>$N$</td>
  <td>Number of memory centers</td>
</tr>
<tr>
  <td>$X \in \mathbb{R}^{B \times T \times D}$</td>
  <td>Hidden states</td>
</tr>
<tr>
  <td>$\mathbf{K} \in \mathbb{R}^{N \times 64}$</td>
  <td>LTM center keys</td>
</tr>
<tr>
  <td>$\mathbf{V} \in \mathbb{R}^{N \times d_v}$</td>
  <td>Center values</td>
</tr>
<tr>
  <td>$\mathbf{h} \in \mathbb{R}^N$</td>
  <td>Trace intensities</td>
</tr>
<tr>
  <td>$\mathbf{e} \in \mathbb{R}^{N \times 4}$</td>
  <td>Emotion vectors</td>
</tr>
<tr>
  <td>$H^3 \in \mathbb{R}^{G \times G \times G}$</td>
  <td>3D intensity terrain</td>
</tr>
<tr>
  <td>$E^3 \in \mathbb{R}^{G \times G \times G \times 4}$</td>
  <td>3D emotion terrain</td>
</tr>
</tbody>
</table>
<h3>7.2 Diffusion and Homeostasis in 3D Terrain</h3>
<h4>7.2.1 Diffusion Equation</h4>
<p>Terrain behaves like &quot;memory foam&quot; with diffusion and homeostasis:</p>
<p>$$H^3 \leftarrow (1 - \lambda_3) H^3 + \alpha_H \nabla^2 H^3$$
$$E^3 \leftarrow (1 - \lambda_3) E^3 + \alpha_E \nabla^2 E^3$$</p>
<p>where $\nabla^2$ is discrete Laplacian operator (6-neighbors):</p>
<p>$$\nabla^2 H_{x,y,z} = \frac{1}{6}\sum_{(dx,dy,dz) \in \mathcal{N}} H_{x+dx,y+dy,z+dz} - H_{x,y,z}$$</p>
<p><strong>Stability condition:</strong> $\alpha \leq 1/6$ (CFL condition)</p>
<h4>7.2.2 Half-life</h4>
<p>For exponential decay $h(t) = h_0 \cdot (1-\lambda)^t$:</p>
<p>$$t_{1/2} = \frac{\ln 2}{\ln(1/(1-\lambda))} \approx \frac{\ln 2}{\lambda}$$</p>
<p>For $\lambda = 3.8 \times 10^{-5}$: $t_{1/2} \approx 18240$ steps $\approx$ 1 year</p>
<h3>7.3 Reading from Memory (TerrainPrior + MemoryAttention)</h3>
<h4>7.3.1 Query Projection to 64D</h4>
<p>$$\mathbf{q}<em>{b,t} = \text{norm}(W_q X</em>{b,t} + b_q) \in \mathbb{R}^{64}$$</p>
<h4>7.3.2 TerrainPrior: 3D bias</h4>
<p><strong>Step A - Projection to 3D:</strong>
$$\mathbf{z}<em>{b,t} = C(\mathbf{q}</em>{b,t}) = \tanh(W_c \mathbf{q}_{b,t} + b_c) \in [-1,1]^3$$</p>
<p><strong>Step B - Grid sampling (trilinear interpolation):</strong>
$$p^H_{b,t} = \text{sample}(H^3, \mathbf{z}<em>{b,t}) \in \mathbb{R}$$
$$p^E</em>{b,t} = \text{sample}(E^3, \mathbf{z}_{b,t}) \in \mathbb{R}^4$$</p>
<p><strong>Step C - 3D→64D boosting:</strong>
$$\tilde{\mathbf{q}}<em>{b,t} = \text{norm}(\mathbf{q}</em>{b,t} + \beta_q W_{pq} [p^H_{b,t}; p^E_{b,t}])$$</p>
<p>where $\beta_q \in [0.01, 0.05]$ is small so 3D prior doesn't override semantics.</p>
<p><strong>Gate prior:</strong>
$$g^{prior}<em>{b,t} = \sigma(a_h p^H</em>{b,t} + \mathbf{a}<em>e^\top p^E</em>{b,t} + b_g)$$</p>
<h4>7.3.3 MemoryAttention: RBF kernel reading</h4>
<p><strong>RBF weights:</strong>
$$w_{b,t,i} = \exp\left(-\frac{|\tilde{\mathbf{q}}_{b,t} - \mathbf{K}_i|^2}{2\sigma^2}\right)$$</p>
<p><strong>Combination with trace intensity:</strong>
$$\pi_{b,t,i} = \text{softmax}<em>i\left(\log(\epsilon + h_i) + \log(w</em>{b,t,i})\right)$$</p>
<p><strong>Read context:</strong>
$$\mathbf{r}^V_{b,t} = \sum_i \pi_{b,t,i} \mathbf{V}<em>i \in \mathbb{R}^{d_v}$$
$$\mathbf{r}^E</em>{b,t} = \sum_i \pi_{b,t,i} \mathbf{e}_i \in \mathbb{R}^4$$</p>
<h4>7.3.4 Final Gate</h4>
<p>$$g_{b,t} = \sigma(W_g [X_{b,t}; \mathbf{r}^V_{b,t}] + u \cdot g^{prior}_{b,t})$$</p>
<h3>7.4 Integration into Transformer</h3>
<p>For layer $\ell$ (top 30% of layers only):</p>
<p>$$Y = X + \text{SA}(\text{LN}(X))$$
$$M = \text{MemAttn}(\text{LN}(Y))$$
$$Y' = Y + g \odot W_m M$$
$$X_{out} = Y' + \text{MLP}(\text{LN}(Y'))$$</p>
<p><strong>Why between SA and MLP:</strong> SA already &quot;understood the sentence&quot;, memory adds historical bias before MLP.</p>
<h3>7.5 Writing to Memory</h3>
<h4>7.5.1 Segmentation</h4>
<p>Hidden states are split into segments (32 tokens):
$$\mathbf{k}<em>s = \text{norm}(\text{pool}({X_t}</em>{t \in s}))$$</p>
<h4>7.5.2 Write Strength</h4>
<p>$$\omega_s = \eta_0 \cdot \sigma(c_n \cdot n_s + c_\delta \cdot \delta_s + c_a \cdot a_s + b_\omega)$$</p>
<p>where:</p>
<ul>
<li>$n_s$: novelty (distance from existing centers)</li>
<li>$\delta_s$: surprise (prediction error from Mirror)</li>
<li>$a_s$: emotional salience ($|\mathbf{e}_s|$)</li>
</ul>
<h4>7.5.3 Center Update</h4>
<p><strong>Find local neighborhood:</strong>
$$\mathcal{N}_s = \text{TopK}_i(\text{sim}(\mathbf{q}^{64}_s, \mathbf{K}_i))$$</p>
<p><strong>RBF write weights:</strong>
$$\bar{w}<em>{s,i} = \frac{w</em>{s,i}}{\sum_{j \in \mathcal{N}<em>s} w</em>{s,j} + \epsilon}$$</p>
<p><strong>Homeostasis (before writing):</strong>
$$h_i \leftarrow (1 - \lambda_{64}) h_i$$
$$\mathbf{e}<em>i \leftarrow (1 - \lambda^E</em>{64})(\mathbf{e}_i - 1) + 1$$
$$\mathbf{V}<em>i \leftarrow (1 - \lambda^V</em>{64}) \mathbf{V}_i$$</p>
<p><strong>Update:</strong>
$$h_i \leftarrow h_i + \omega_s \bar{w}_{s,i}$$
$$\mathbf{V}_i \leftarrow \mathbf{V}<em>i + \alpha_V \omega_s \bar{w}</em>{s,i} (\mathbf{v}_s - \mathbf{V}_i)$$
$$\mathbf{e}_i \leftarrow \mathbf{e}<em>i + \alpha_E \omega_s \bar{w}</em>{s,i} (\mathbf{\epsilon}_s - \mathbf{e}_i)$$</p>
<h4>7.5.4 Creating New Center</h4>
<p>When local coverage is low:
$$c_s = \sum_{i \in \mathcal{N}<em>s} w</em>{s,i}$$</p>
<p>If $c_s &lt; \tau_{new}$:
$$\mathbf{K}<em>{new} = \mathbf{q}^{64}<em>s, \quad \mathbf{V}</em>{new} = \mathbf{v}<em>s, \quad h</em>{new} = \omega_s, \quad \mathbf{e}</em>{new} = \mathbf{\epsilon}_s$$</p>
<h3>7.6 Writing to 3D Terrain</h3>
<p><strong>Projection to 3D:</strong>
$$\mathbf{z}_s = C(\mathbf{q}^{64}_s) \in [-1,1]^3$$</p>
<p><strong>Gaussian splat:</strong>
$$\Delta H^3(\mathbf{u}) = \omega_s \cdot \exp\left(-\frac{|\mathbf{u} - \mathbf{z}_s|^2}{2\sigma_3^2}\right)$$</p>
<p><strong>Update:</strong>
$$H^3 \leftarrow H^3 + \eta_3 \Delta H^3$$</p>
<h3>7.7 3D→64D Boosting During Writing</h3>
<p>Terrain influences write strength:
$$m_s = 1 + \rho \cdot \tanh(\gamma_H p^H_s)$$
$$\mathbf{\epsilon}'_s = (1 - \rho_E) \mathbf{\epsilon}_s + \rho_E p^E_s$$
$$\omega'_s = \omega_s \cdot m_s$$</p>
<p><strong>Interpretation:</strong> In places with history, the system is more sensitive.</p>
<h3>7.8 Consolidation STM → LTM</h3>
<h4>7.8.1 Fatigue</h4>
<p>$$F \leftarrow (1 - \lambda_F) F + \sum_s \omega^{stm}_s$$</p>
<p>When $F &gt; \Theta$ → sleep.</p>
<h4>7.8.2 Consolidation</h4>
<ol>
<li>Select top-M centers by $h^s_i$</li>
<li>Mapping 16D → 64D: $\hat{\mathbf{q}}^{64}_i = \text{norm}(U \mathbf{K}^s_i)$</li>
<li>Write to LTM</li>
<li>Terrain transfer: $H^3 \leftarrow H^3 + \xi_H \cdot \text{blur}(H^3_s)$</li>
</ol>
<h4>7.8.3 STM Normalization</h4>
<p>$$h^s_i \leftarrow \log(1 + h^s_i)$$
$$\mathbf{V}^s_i \leftarrow \frac{\mathbf{V}^s_i}{1 + |\mathbf{V}^s_i|/c_V}$$
$$\mathbf{e}^s_i \leftarrow \tanh(\mathbf{e}^s_i)$$
$$F \leftarrow \rho_F \cdot F$$</p>
<h3>7.9 Merge/Prune</h3>
<h4>7.9.1 Merge Similar Centers</h4>
<p>If $\text{sim}(\mathbf{K}<em>i, \mathbf{K}<em>j) &gt; \tau</em>{merge}$:
$$h</em>{new} = h_i + h_j$$
$$\mathbf{K}_{new} = \text{norm}\left(\frac{h_i \mathbf{K}_i + h_j \mathbf{K}_j}{h_i + h_j}\right)$$</p>
<h4>7.9.2 Prune</h4>
<p>Remove center when:</p>
<ul>
<li>$h_i &lt; \tau_h$ (weak trace)</li>
<li>$u_i$ small (low usage)</li>
<li>$a_i$ large (old)</li>
</ul>
<h3>7.10 FiLM Emotion Modulation</h3>
<p>In MLP layers:
$$\mathbf{u} \mapsto \alpha(\mathbf{E}) \odot \mathbf{u} + \beta(\mathbf{E})$$</p>
<p>where $\alpha, \beta$ are linear projections from emotion vector.</p>
<p><strong>Initialization:</strong> $\alpha = 1, \beta = 0$ (identity)</p>


<h2>8. Implementation Details</h2>
<h3>8.1 Project Structure</h3>
<pre><code>BioCortexAI/
├── Model Core
│   ├── config.py               # Central configuration
│   ├── model.py                # Transformer architecture
│   └── plant_net.py            # PlantNet with Cognitive Memory
│
├── Digital Mirror
│   ├── mirror_module.py        # Phenomenological pipeline
│   ├── mirror_integration.py   # Generation integration
│   └── swap_vector_utils.py    # Embedding-space swap
│
├── Cognitive Memory
│   ├── __init__.py             # Exports and factory
│   ├── config.py               # Memory configuration
│   ├── terrain_3d.py           # 3D terrain with diffusion
│   ├── memory_centers.py       # 64D/16D kernel-poles
│   ├── projections.py          # Projection layers
│   ├── terrain_prior.py        # TerrainPrior module
│   ├── memory_attention.py     # MemoryAttention with RBF
│   ├── memory_block.py         # Integration block + FiLM
│   ├── writer.py               # Segment writing
│   ├── consolidation.py        # STM→LTM consolidation
│   └── persistence.py          # Save/Load
│
├── Training Scripts
│   ├── pretrain.py             # Pre-training
│   ├── finetune.py             # Fine-tuning
│   └── export_model.py         # Model export
│
├── Inference
│   ├── generate.py             # CLI generation with Mirror
│   └── chat_ui.py              # Gradio web interface
│
└── Tools
    ├── sentiment_analyzer.py   # Sentiment analysis
    ├── visualize_memory.py     # 3D memory visualization
    └── test_*.py               # Tests
</code></pre>
<h3>8.2 Key Classes</h3>
<h4>8.2.1 Terrain3D</h4>
<pre><code class="language-python">class Terrain3D:
    &quot;&quot;&quot;3D terrain layer with diffusion and homeostasis.&quot;&quot;&quot;
    
    def __init__(self, resolution=48, n_emotions=4, 
                 alpha_h=0.002, alpha_e=0.001, leak=5e-5):
        self.H = torch.zeros(resolution, resolution, resolution)
        self.E = torch.ones(resolution, resolution, resolution, n_emotions)
        self.laplacian_kernel = self._create_laplacian_kernel()
    
    def step(self):
        &quot;&quot;&quot;One step of diffusion + homeostasis.&quot;&quot;&quot;
        laplacian_H = self._compute_laplacian(self.H)
        laplacian_E = self._compute_laplacian(self.E)
        
        # H³ ← (1-λ)H³ + α∇²H³
        self.H = (1 - self.leak) * self.H + self.alpha_h * laplacian_H
        self.E = (1 - self.leak) * (self.E - 1) + 1 + self.alpha_e * laplacian_E
    
    def sample(self, positions):
        &quot;&quot;&quot;Trilinear sampling.&quot;&quot;&quot;
        # positions: [B, T, 3] in [-1, 1]
        # Convert to grid coordinates and interpolate
        
    def splat(self, positions, intensities, emotions, sigma=0.1):
        &quot;&quot;&quot;Gaussian splat writing.&quot;&quot;&quot;
        # For each position add Gaussian blob
</code></pre>
<h4>8.2.2 MemoryCenters</h4>
<pre><code class="language-python">class MemoryCenters:
    &quot;&quot;&quot;Set of memory centers with RBF kernel operations.&quot;&quot;&quot;
    
    def __init__(self, n_centers, d_key, d_value, d_emotion=4):
        self.K = torch.randn(n_centers, d_key)  # Keys
        self.V = torch.zeros(n_centers, d_value)  # Values
        self.h = torch.zeros(n_centers)  # Intensities
        self.e = torch.ones(n_centers, d_emotion)  # Emotions
        self.usage = torch.zeros(n_centers)  # Usage
        self.age = torch.zeros(n_centers)  # Age
        self.active = torch.zeros(n_centers, dtype=torch.bool)
    
    def read(self, queries, top_k=32):
        &quot;&quot;&quot;RBF reading from memory.&quot;&quot;&quot;
        weights, indices = self.compute_rbf_weights(queries, top_k)
        r_V = (weights.unsqueeze(-1) * self.V[indices]).sum(-2)
        r_E = (weights.unsqueeze(-1) * self.e[indices]).sum(-2)
        return r_V, r_E, weights, indices
    
    def write(self, keys, values, emotions, intensities, top_k=16):
        &quot;&quot;&quot;RBF writing to memory.&quot;&quot;&quot;
        # Find nearest centers and update them
        # Optionally create new center
</code></pre>
<h4>8.2.3 MemoryWriter</h4>
<pre><code class="language-python">class MemoryWriter:
    &quot;&quot;&quot;Writer for cognitive memory.&quot;&quot;&quot;
    
    def segment_hidden_states(self, hidden_states, pool_method=&quot;mean&quot;):
        &quot;&quot;&quot;Splits hidden states into segments.&quot;&quot;&quot;
        
    def compute_write_strength(self, q_ltm, emotions, ltm_centers, surprise=None):
        &quot;&quot;&quot;ω = η₀·σ(c_n·novelty + c_δ·surprise + c_a·emotion + b)&quot;&quot;&quot;
        
    def write_to_memory(self, hidden_states, emotions,
                        ltm_centers, stm_centers,
                        ltm_terrain, stm_terrain, surprise=None):
        &quot;&quot;&quot;Main function for writing.&quot;&quot;&quot;
</code></pre>
<h3>8.3 Configuration</h3>
<pre><code class="language-python"># config.py - key parameters

# Model
embedding_dim = 256
n_layers = 8
n_heads = 8

# PlantNet
USE_PLANT_NETWORK = True
PLANT_NET_STATE_FILE = &quot;plant_net_state.json&quot;

# Cognitive Memory
USE_COGNITIVE_TERRAIN = True
COGNITIVE_TERRAIN_DIM = 64

# Digital Mirror
USE_MIRROR_MODULE = True
MIRROR_LAMBDA_DEIXIS = 1.0
MIRROR_LAMBDA_STYL = 0.3
MIRROR_SWAP_METHOD = &quot;embedding&quot;
MIRROR_ERROR_THRESHOLD_LOW = 0.25
MIRROR_ERROR_THRESHOLD_HIGH = 0.60
</code></pre>
<h3>8.4 Persistence</h3>
<pre><code class="language-python">def save_memory_state(path, config, ltm_centers, stm_centers, 
                      ltm_terrain, stm_terrain):
    &quot;&quot;&quot;Saves complete memory state.&quot;&quot;&quot;
    state = {
        &quot;version&quot;: &quot;2.0&quot;,
        &quot;config&quot;: asdict(config),
        &quot;ltm_centers&quot;: ltm_centers.state_dict_custom(),
        &quot;stm_centers&quot;: stm_centers.state_dict_custom(),
        &quot;ltm_terrain&quot;: ltm_terrain.state_dict_custom(),
        &quot;stm_terrain&quot;: stm_terrain.state_dict_custom(),
        &quot;timestamp&quot;: time.time()
    }
    torch.save(state, path)

def load_memory_state(path, device=&quot;cpu&quot;):
    &quot;&quot;&quot;Loads memory state from file.&quot;&quot;&quot;
    state = torch.load(path, map_location=device)
    # Object reconstruction
    return state
</code></pre>


<h2>9. Component Integration</h2>
<h3>9.1 Data Flow During Generation</h3>
<pre><code class="language-python">def generate_with_mirror(model, tokenizer, device, 
                         conversation_tokens, new_input_tokens,
                         previous_user_hidden=None):
    &quot;&quot;&quot;Generation with Mirror Prediction Loop.&quot;&quot;&quot;
    
    # 1. Generate response
    response_tokens, hidden_states = generate_base(
        model, tokenizer, device, 
        conversation_tokens + new_input_tokens,
        return_all_hidden=True
    )
    response_text = tokenizer.decode(response_tokens)
    
    # 2. Mirror context swap
    swapped_context, swapped_tokens = prepare_mirror_context(
        conversation_tokens, response_text, tokenizer
    )
    
    # 3. Generate expected user response
    expected_tokens, expected_hidden = generate_base(
        model, tokenizer, device, swapped_tokens,
        max_new_tokens=50, return_all_hidden=True
    )
    
    # 4. Store expectation
    expectation_buffer.store(expected_hidden)
    
    # 5. Compare with previous response (if exists)
    prediction_result = None
    if previous_user_hidden is not None:
        prediction_result = compute_prediction_error(
            expectation_buffer.vectors,
            previous_user_hidden
        )
        
        # 6. Apply to PlantNet
        model.plant_layer.update_hormones(prediction_result.hormone_deltas)
    
    return {
        &quot;response&quot;: response_text,
        &quot;response_hidden&quot;: hidden_states,
        &quot;prediction_result&quot;: prediction_result
    }
</code></pre>
<h3>9.2 Mirror → Memory Connection</h3>
<p>Prediction error from Mirror influences memory write strength:</p>
<pre><code class="language-python"># In generate.py
surprise_signal = None
if result.get(&quot;prediction_result&quot;) is not None:
    prediction_error = result[&quot;prediction_result&quot;].prediction_error
    surprise_signal = min(1.0, prediction_error)

# In plant_net.py
model.plant_layer.update_state(
    logits, hidden_states, prompt_text,
    surprise=surprise_signal  # &lt;-- Connection
)

# In writer.py
omega = η_0 * σ(c_n*novelty + c_δ*surprise + c_a*emotion + b)
#                              ↑
#                         surprise is used here
</code></pre>
<h3>9.3 Hormonal Modulation</h3>
<pre><code class="language-python">class PlantLayer:
    def get_global_hormones(self):
        &quot;&quot;&quot;Returns global hormonal state.&quot;&quot;&quot;
        raw = self.network.global_hormone_state()
        
        # EMA smoothing
        for h in raw:
            self._global_ema[h] = 0.9 * self._global_ema[h] + 0.1 * raw[h]
        
        # Blend with memory emotions
        if self._memory_emotions is not None:
            gate_value = self._memory_gate.mean()
            for i, name in enumerate(['dopamine', 'serotonin', 
                                       'cortisol', 'oxytocin']):
                historical = self._memory_emotions[:,:,i].mean()
                self._global_ema[name] = (
                    (1 - gate_value * 0.3) * self._global_ema[name] +
                    gate_value * 0.3 * historical
                )
        
        return self._global_ema
</code></pre>
<h3>9.4 Mood Visualization</h3>
<pre><code class="language-python">def get_mood_visualization(hormones):
    &quot;&quot;&quot;Converts hormones to emoji and color.&quot;&quot;&quot;
    dopamine = hormones.get('dopamine', 1.0)
    serotonin = hormones.get('serotonin', 1.0)
    cortisol = hormones.get('cortisol', 1.0)
    oxytocin = hormones.get('oxytocin', 1.0)
    
    # Valence: serotonin + oxytocin - cortisol
    valence = (serotonin + oxytocin) / 2 - cortisol / 2
    
    # Arousal: dopamine
    arousal = dopamine - 1.0
    
    if valence &gt; 0.15:
        if arousal &gt; 0.1:
            return &quot;😊&quot;, &quot;#4CAF50&quot;  # Happy, energetic
        else:
            return &quot;😌&quot;, &quot;#8BC34A&quot;  # Content, calm
    elif valence &lt; -0.15:
        if arousal &gt; 0.1:
            return &quot;😰&quot;, &quot;#FF5722&quot;  # Anxious
        else:
            return &quot;😔&quot;, &quot;#9E9E9E&quot;  # Sad
    else:
        return &quot;😐&quot;, &quot;#FFC107&quot;  # Neutral
</code></pre>


<h2>10. Experimental Results</h2>
<h3>10.1 Component Testing</h3>
<h4>10.1.1 Cognitive Memory Tests</h4>
<pre><code>test_cognitive_memory.py: 8/8 passed ✅
- test_terrain_diffusion
- test_terrain_sample_splat
- test_memory_centers_read_write
- test_memory_block_integration
- test_writer_segmentation
- test_consolidation
- test_persistence
- test_full_pipeline
</code></pre>
<h4>10.1.2 Integration Tests</h4>
<pre><code>test_integration.py: 3/3 passed ✅
- test_mirror_swap_roundtrip
- test_plantnet_hormone_update
- test_memory_write_with_surprise
</code></pre>
<h3>10.2 Mathematical Verification</h3>
<p>All key formulas from <code>plan.md</code> were verified (see <code>VERIFICATION_REPORT.md</code>):</p>
<table>

<tbody><tr>
  <th>Component</th>
  <th>Status</th>
</tr>

</tbody><tbody>
<tr>
  <td>Diffusion + homeostasis</td>
  <td>✅ Implemented correctly</td>
</tr>
<tr>
  <td>TerrainPrior</td>
  <td>✅ Query shift + gate prior</td>
</tr>
<tr>
  <td>MemoryAttention</td>
  <td>✅ RBF kernel + softmax(log(h)+log(w))</td>
</tr>
<tr>
  <td>Transformer integration</td>
  <td>✅ Between SA and MLP in top 30%</td>
</tr>
<tr>
  <td>Writing</td>
  <td>✅ Segmentation, RBF, 3D→64D boost</td>
</tr>
<tr>
  <td>Consolidation</td>
  <td>✅ Fatigue, sleep, normalization</td>
</tr>
<tr>
  <td>Merge/Prune</td>
  <td>✅ Capacity management</td>
</tr>
</tbody>
</table>
<h3>10.3 Diffusion Stability</h3>
<p>For configuration $\alpha_H = 0.002$, $\lambda_3 = 5 \times 10^{-5}$:</p>
<p>$$|1 - \lambda + \alpha \cdot \mu| &lt; 1$$</p>
<ul>
<li>For $\mu = 0$: $|0.99995| &lt; 1$ ✅</li>
<li>For $\mu = -6$: $|0.988| &lt; 1$ ✅</li>
</ul>
<p>System is operationally stable.</p>
<h3>10.4 Observed Behavior</h3>
<ol>
<li><strong>Emotional stability grows with experience</strong>: 3D→64D feedback ensures consistent emotional responses</li>
<li><strong>Memories gradually fade</strong>: Half-life ~1 year matches design</li>
<li><strong>Consolidation works</strong>: STM regularly transfers to LTM</li>
<li><strong>Mirror learns</strong>: Prediction error decreases with repeated interactions</li>
</ol>


<h2>11. Conclusion and Future Work</h2>
<h3>11.1 Achieved Results</h3>
<p>BioCortexAI successfully integrates three biologically inspired modules:</p>
<ol>
<li><strong>PlantNet</strong>: Dynamic hormonal system modulates generation</li>
<li><strong>Digital Mirror</strong>: Model anticipates user reactions and learns from errors</li>
<li><strong>Cognitive Memory</strong>: Two-layer persistent memory with diffusion</li>
</ol>
<p>Key innovations:</p>
<ul>
<li><strong>Stateful LLM</strong>: Model has internal &quot;mood&quot; influencing outputs</li>
<li><strong>Self-perception</strong>: Phenomenological reflection of own outputs</li>
<li><strong>Long-term learning</strong>: Memory persists across conversations</li>
</ul>
<h3>11.2 Limitations</h3>
<ol>
<li><strong>Scalability</strong>: Tested on small model (13M parameters)</li>
<li><strong>Language dependency</strong>: Deictic swap optimized for Czech</li>
<li><strong>Computational cost</strong>: 3D terrain and RBF attention add latency</li>
<li><strong>Empirical tuning</strong>: Many hyperparameters require tuning</li>
</ol>
<h3>11.3 Future Work</h3>
<ul>
<li>[ ] <strong>Scaling</strong>: Testing on larger models (1B+ parameters)</li>
<li>[ ] <strong>Multilingualism</strong>: Universal embedding-space swap</li>
<li>[ ] <strong>Adaptive λ</strong>: Learning optimal mirror axes</li>
<li>[ ] <strong>User model</strong>: Long-term user profiling</li>
<li>[ ] <strong>Multimodal memory</strong>: Extension to images/audio</li>
<li>[ ] <strong>Hierarchical consolidation</strong>: Multiple memory levels</li>
<li>[ ] <strong>Neuroscience validation</strong>: Comparison with biological data</li>
</ul>
<h3>11.4 Concluding Remarks</h3>
<p>BioCortexAI represents a step toward AI systems with richer internal dynamics. Integration of hormonal modulation, self-perception, and persistent memory opens new possibilities for creating adaptive and empathetic conversational agents.</p>


<h2>12. References</h2>
<h3>Theoretical Foundations</h3>
<ol>
<li><p><strong>Atkinson, R.C., &amp; Shiffrin, R.M. (1968)</strong>. Human memory: A proposed system and its control processes. <em>Psychology of Learning and Motivation</em>, 2, 89-195.</p>
</li>
<li><p><strong>Friston, K. (2010)</strong>. The free-energy principle: A unified brain theory? <em>Nature Reviews Neuroscience</em>, 11(2), 127-138.</p>
</li>
<li><p><strong>Husserl, E. (1913)</strong>. <em>Ideas: General Introduction to Pure Phenomenology</em>. Martinus Nijhoff.</p>
</li>
<li><p><strong>Merleau-Ponty, M. (1945)</strong>. <em>Phénoménologie de la Perception</em>. Gallimard.</p>
</li>
</ol>
<h3>Technical References</h3>
<ol>
<li><p><strong>Vaswani, A., et al. (2017)</strong>. Attention Is All You Need. <em>NeurIPS</em>.</p>
</li>
<li><p><strong>Su, J., et al. (2021)</strong>. RoFormer: Enhanced Transformer with Rotary Position Embedding. <em>arXiv:2104.09864</em>.</p>
</li>
<li><p><strong>Shazeer, N. (2020)</strong>. GLU Variants Improve Transformer. <em>arXiv:2002.05202</em>.</p>
</li>
<li><p><strong>Perez, E., et al. (2018)</strong>. FiLM: Visual Reasoning with a General Conditioning Layer. <em>AAAI</em>.</p>
</li>
<li><p><strong>Lewis, P., et al. (2020)</strong>. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. <em>NeurIPS</em>.</p>
</li>
</ol>
<h3>Implementation Inspiration</h3>
<ol>
<li><p><strong>LLaMA</strong>: Touvron, H., et al. (2023). LLaMA: Open and Efficient Foundation Language Models. <em>arXiv:2302.13971</em>.</p>
</li>
<li><p><strong>Mistral</strong>: Jiang, A.Q., et al. (2023). Mistral 7B. <em>arXiv:2310.06825</em>.</p>
</li>
</ol>


<h2>Appendix A: Complete Configuration</h2>
<pre><code class="language-python"># cognitive_memory/config.py - MemoryConfig

@dataclass
class MemoryConfig:
    # Dimensions
    d_model: int = 256
    d_memory_key: int = 64
    d_stm_key: int = 16
    d_memory_value: int = 128
    d_emotion: int = 4
    terrain_resolution: int = 48
    n_ltm_centers: int = 1024
    n_stm_centers: int = 256
    
    # LTM (half-life ~1 year)
    ltm_leak: float = 3.8e-5
    ltm_alpha_value: float = 0.03
    ltm_alpha_emotion: float = 0.01
    ltm_sigma_read: float = 0.5
    ltm_top_k_read: int = 32
    
    # LTM 3D terrain
    terrain_ltm_lambda: float = 5e-5
    terrain_ltm_alpha_h: float = 0.002
    terrain_ltm_alpha_e: float = 0.001
    
    # STM (half-life days-weeks)
    stm_leak: float = 5e-3
    stm_alpha_value: float = 0.1
    stm_sigma_read: float = 0.4
    
    # Writing
    segment_size: int = 32
    write_strength_base: float = 0.1
    write_novelty_weight: float = 0.4
    write_surprise_weight: float = 0.3
    write_emotion_weight: float = 0.3
    
    # Consolidation
    fatigue_threshold: float = 10.0
    consolidation_top_m: int = 128
    normalization_rho_f: float = 0.2
    
    # Gate
    gate_bias: float = -2.5
    memory_layer_start_ratio: float = 0.7
</code></pre>


<h2>Appendix B: Tissue Map</h2>
<pre><code class="language-python"># PlantNet structure 9×11

TISSUE_MAP = [
    # Row 0 (top)
    [Sensor-C, Sensor-Q, Structural-O, Structural-C,
     Memory-C, Memory-O, Memory-C,
     Structural-O, Structural-C, Sensor-Q, Sensor-O],
    
    # Rows 1-3: Alternating pattern
    # ...
    
    # Row 4 (center) - more Memory cells
    [Sensor-Q, Sensor-Q, Structural-O, Structural-O,
     Memory-C, Memory-C, Memory-Q,
     Structural-O, Structural-O, Sensor-Q, Sensor-Q],
    
    # Rows 5-7: Alternating pattern
    # ...
    
    # Row 8 (bottom)
    [Sensor-C, Sensor-Q, Structural-O, Structural-O,
     Memory-C, Memory-O, Memory-C,
     Structural-O, Structural-C, Sensor-Q, Sensor-O],
]

# Legend:
# C = CAUTIOUS, O = OPTIMISTIC, Q = CURIOUS
# Sensor = sensitive to inputs
# Memory = larger associative memory
# Structural = stabilizing
</code></pre>


<p><strong>Public code parts repository:</strong> https://github.com/your-repo/BioCortexAI
<strong>(c) 2025-2026 OpenTechLab Jablonec nad Nisou s.r.o.</strong><br>
<strong>Author: Michal Seidl</strong><br>
<strong>DOI: 10.5281/zenodo.18196035</strong></p>
        </div>
    </div>
</div>

      
        
          <script src="/static/dist/js/manifest.14806f97361fb304.js"></script>
<script src="/static/dist/js/2210.fea8dceff8145a9a.js"></script>
<script src="/static/dist/js/6874.c72e69d9ad93526c.js"></script>
<script src="/static/dist/js/previewer_theme.bb8c64d490ae24f0.js"></script>
        
    
  </body>
</html>
