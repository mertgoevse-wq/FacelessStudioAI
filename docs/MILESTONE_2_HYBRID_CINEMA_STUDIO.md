# Milestone 2: Hybrid Cinema Studio — Vollständige Spezifikation

**Datum:** 2026-12-04  
**Status:** INITIERUNG  
**Voraussetzung:** Milestone 1 ABGESCHLOSSEN ✅ (Core Pipeline, Remotion 4.x, Playwright Capture, Web Control Center)

---

## Übersicht

Milestone 2 transformiert Faceless Studio AI von einer **einzelnen Video-Pipeline** in ein **autonomes hybrides Kino-Studio** mit:

- **Referenz-Intelligenz** (REA-Video + VIDEO.md) für Stilanpassung an Vorbilder
- **Universellem AI-Provider-Hub** (Direct NVIDIA NIM, Groq, Gemini, Antigravity, Kilo, Mistral, OpenRouter, OpenCode Zen, Cloudflare Workers AI, Hugging Face, OmniRoute + Local: LM Studio, Ollama, llama.cpp, ComfyUI)
- **Adaptivem Routing & Kostenoptimierung** (Semantic Router + Kosten-Modell)
- **Multi-Agenten Produktions-Engine** (Planner → Researcher → Writer → Director → Editor → QA → Publisher)
- **Hardware-bewusstem Scheduling** (GPU/CPU Affinität, VRAM-Budget, Thermal Throttling)
- **Interaktiven Director-Modi** (Autonom / Supervised / Collaborative / Manual)
- **Open-Source Integrationen** (Google Flow, Cap, REA-Video, Remotion, FFmpeg)
- **Medien-Generierung** (TTS, Music, SFX, Video, Image, Avatar, Motion Capture)
- **Pixel-Art Animation Pipeline** (Aseprite → Remotion, 8/16-bit Palette, Frame-perfect Timing)
- **Professionellem Audio/Video Editing** (DAW-ähnlich, Multi-Track, Loudness EBU R128, Color Grading)
- **Qualitätskontrolle & Gates** (CLIP-Score, VMAF, Audio Loudness, Policy Guardrails)
- **Persistenter Memory & Wissensgraph** (SQLite + Vektoren + GraphRAG)
- **Windows Installer & Auto-Update** (MSIX/NSIS, Code-Signing, Delta-Updates)

---

## 1. REA-Video Referenz-Intelligenz

### 1.1 VIDEO.md Format (Strukturierte Video-Analyse)

```markdown
# VIDEO.md — Referenz-Analyse für: [Titel/URL]

## Meta
- **source_url**: https://...
- **source_type**: youtube | tiktok | reels | local | drive
- **duration_sec**: 60
- **resolution**: 1080x1920
- **fps**: 30
- **aspect_ratio**: 9:16
- **codec**: h264
- **bitrate_kbps**: 8000
- **loudness_lufs**: -14.2
- **true_peak_db**: -1.0
- **analyzed_at**: 2026-12-04T10:00:00Z
- **analyzer_version**: rea-video-1.0

## Visual DNA
### Color Palette (Top 8 Farben, HEX + Anteil %)
- #FF6B35 (23%) — Brand Orange
- #1A1A2E (18%) — Deep Navy Background
- #FFFFFF (15%) — Pure White Text
- #00D4AA (12%) — Accent Teal
- #F7F7F7 (10%) — Light Gray
- #E8E8E8 (8%) — Medium Gray
- #FFD700 (7%) — Gold Highlights
- #2D2D2D (7%) — Dark Gray

### Lighting Style
- **key_light**: "soft_top_down" | "rim" | "three_point" | "practical"
- **fill_ratio**: 0.3
- **color_temperature_k**: 5600
- **contrast_ratio**: 4.5:1
- **vignette**: 0.15

### Composition Rules
- **safe_zones**: {top: 0.15, bottom: 0.25, left: 0.05, right: 0.05}
- **rule_of_thirds_adherence**: 0.85
- **center_bias**: 0.6
- **negative_space_ratio**: 0.35

### Motion Signature
- **avg_camera_velocity_px_per_sec**: 120
- **cut_frequency_per_min**: 8.5
- **transition_types**: ["hard_cut", "whip_pan", "zoom_in", "match_cut"]
- **transition_distribution**: {hard_cut: 0.6, whip_pan: 0.2, zoom_in: 0.15, match_cut: 0.05}
- **motion_blur_intensity**: 0.3
- **stabilization**: "warp_stabilizer_light"

### Typography DNA
- **primary_font**: "Inter Bold"
- **secondary_font**: "Inter Regular"
- **font_scale_ratio**: 1.618
- **line_height**: 1.3
- **letter_spacing**: 0.02
- **text_animation_style**: "word_by_word_slide_up"
- **caption_position": "lower_third_120px"
- **caption_bg_opacity**: 0.7
- **caption_bg_color": "#000000"

### Brand Elements
- **logo_placement": "top_right_corner"
- **logo_animation": "fade_in_scale"
- **watermark_opacity": 0.3
- **intro_outro_template": "branded_6s_intro_4s_outro"

## Audio DNA
### Voice Profile
- **speaker_id**: "sascha_v1"
- **gender": "male"
- **age_range": "25-35"
- **accent": "neutral_us"
- **speaking_rate_wpm": 155
- **pitch_hz": 110
- **pitch_variance": 0.15
- **energy_level": 0.7
- **breathiness": 0.1
- **clarity": 0.9

### Music Bed
- **genre": "ambient_electronic"
- **bpm": 95
- **key": "A_minor"
- **energy": 0.3
- **valence": 0.4
- **instrumentation": ["synth_pad", "sub_bass", "light_percussion"]
- **ducking_depth_db": -20
- **ducking_attack_ms": 100
- **ducking_release_ms": 500

### SFX Palette
- **whoosh**: {file: "whoosh_01.wav", volume_db: -6, trigger: "section_transition"}
- **click**: {file: "ui_click_01.wav", volume_db: -12, trigger: "tag_animation"}
- **pop**: {file: "pop_01.wav", volume_db: -8, trigger: "counter_milestone"}
- **typing**: {file: "keyboard_typing_loop.wav", volume_db: -18, trigger: "code_section", loop: true}
- **success_chime**: {file: "success_01.wav", volume_db: -4, trigger: "stars_countup_complete"}

## Scene Graph (Zeitliche Struktur)
| Scene | Start | End | Duration | Type | Description | Assets |
|-------|-------|-----|----------|------|-------------|--------|
| 0 | 0.0 | 6.0 | 6.0 | intro | Logo Animation + Title | logo.png, bg_music |
| 1 | 6.0 | 18.0 | 12.0 | repo_card | LangChain Hero + Terminal | hero.png, terminal.webm |
| 2 | 18.0 | 30.0 | 12.0 | repo_card | LlamaIndex Hero + Code | hero.png, snippet.png |
| 3 | 30.0 | 42.0 | 12.0 | repo_card | StableDiffusion Hero + Stats | hero.png, stats.json |
| 4 | 42.0 | 54.0 | 12.0 | repo_card | Ollama Hero + Terminal | hero.png, terminal.webm |
| 5 | 54.0 | 60.0 | 6.0 | outro | CTA + Character Ref | sascha_ref.jpg |

## Editing Decisions (Regeln für Remotion Template)
- **pace_profile": "steady_accelerating"
- **caption_style": "tiktok_word_by_word_3000ms"
- **broll_insertion_rule": "every_repo_section_hero_terminal"
- **character_cut_in_rule": "outro_only_static_camera"
- **color_grade_lut": "cine_log_to_rec709.cube"
- **export_settings": {codec: "h264", preset: "slow", crf: 18, profile: "high", level: "4.1"}

## Quality Gates (Muss-Kriterien für Nachbau)
- **min_clip_score": 0.82
- **min_vmaf": 92
- **target_loudness_lufs": -14.0
- **max_true_peak_db": -1.0
- **max_caption_overflow_chars": 42
- **min_caption_confidence": 0.9
- **max_audio_sync_drift_ms": 40
```

### 1.2 REA-Video Integration

```python
# scripts/integrations/rea_video_analyzer.py
class REAVideoAnalyzer:
    """Wrapper um REA-Video für automatische VIDEO.md Extraktion"""
    
    def __init__(self, rea_video_path: str = "./rea-video"):
        self.rea_path = Path(rea_video_path)
        self.capsule_cinema = self.rea_path / "integrations" / "capsule_cinema"
        self.run_remake = self.rea_path / "scripts" / "run_remake.py"
        self.to_capsule = self.rea_path / "scripts" / "to_capsule.py"
    
    async def analyze_reference(self, video_path: str, output_dir: str) -> VideoDNA:
        """
        1. Video via REA-Video capsule_cinema analysieren
        2. VIDEO.md generieren
        3. Style-DNA als JSON serialisieren für Template-Matching
        """
        # 1. Frame-Extraktion + Analyse via REA
        # 2. CLIP-Embeddings für visuelle Ähnlichkeit
        # 3. Audio-Analyse (Loudness, Speaker, Music)
        # 4. Scene-Detection (PySceneDetect / REA)
        # 5. VIDEO.md schreiben
        
    async def extract_style_dna(self, video_path: str) -> StyleDNA:
        """Extrahiert nur die Style-DNA (Colors, Typography, Motion, Audio)"""
        
    async def match_template(self, style_dna: StyleDNA, templates_dir: str) -> TemplateMatch:
        """Findet bestes Remotion-Template basierend auf Style-DNA Similarity"""
```

### 1.3 Template Preview System

```typescript
// src/TemplatePreview.tsx
interface TemplatePreviewProps {
  styleDNA: StyleDNA;
  referenceVideo: string; // Pfad zum Referenz-Video
  templateId: string;
}

export const TemplatePreview: React.FC<TemplatePreviewProps> = ({ 
  styleDNA, 
  referenceVideo, 
  templateId 
}) => {
  // Side-by-Side: Referenz-Video links, Template-Render rechts
  // Sync-Scrubber für frame-genauen Vergleich
  // Diff-Overlay (Color, Layout, Timing)
  // "Apply Style" Button → schreibt Style-DNA in Projekt-Config
};
```

---

## 2. Universeller AI Provider Hub (M2B — SOFORT STARTEN)

### 2.1 Provider Registry Architecture

```python
# scripts/providers/__init__.py
from abc import ABC, abstractmethod
from enum import Enum
from dataclasses import dataclass
from typing import Dict, List, Optional, AsyncIterator, Any
import asyncio

class ProviderType(str, Enum):
    # Cloud APIs
    NVIDIA_NIM = "nvidia_nim"
    GROQ = "groq"
    GEMINI = "gemini"
    ANTIGRAVITY = "antigravity"
    KILO = "kilo"
    MISTRAL = "mistral"
    OPENROUTER = "openrouter"
    OPENCODE_ZEN = "opencode_zen"
    CLOUDFLARE_WORKERS_AI = "cloudflare_workers_ai"
    HUGGING_FACE = "hugging_face"
    OMNIROUTE = "omniroute"
    
    # Local Backends
    LM_STUDIO = "lm_studio"
    OLLAMA = "ollama"
    LLAMA_CPP = "llama_cpp"
    COMFYUI = "comfyui"

class ModelCapability(str, Enum):
    TEXT_GENERATION = "text_generation"
    TTS = "tts"
    VIDEO_GENERATION = "video_generation"
    IMAGE_GENERATION = "image_generation"
    EMBEDDINGS = "embeddings"
    AUDIO_TRANSCRIPTION = "audio_transcription"
    CODE_GENERATION = "code_generation"
    REASONING = "reasoning"

@dataclass
class ModelInfo:
    id: str
    name: str
    provider: ProviderType
    capabilities: List[ModelCapability]
    max_tokens: int
    cost_per_1k_input: float
    cost_per_1k_output: float
    cost_per_1k_embedding: float = 0.0
    cost_per_second_video: float = 0.0
    cost_per_second_audio: float = 0.0
    context_window: int = 4096
    latency_p50_ms: int = 1000
    latency_p99_ms: int = 5000
    quality_score: float = 0.8  # 0-1, subjective benchmark
    local: bool = False
    vram_required_gb: float = 0.0
    ram_required_gb: float = 0.0

class BaseProvider(ABC):
    def __init__(self, config: ProviderConfig):
        self.config = config
        self.rate_limiter = TokenBucket(config.rate_limit_rps, config.burst_limit)
        self.circuit_breaker = CircuitBreaker(config.failure_threshold, config.recovery_timeout)
        self.cost_tracker = CostTracker()
        self.client = self._create_client()
    
    @abstractmethod
    async def list_models(self) -> List[ModelInfo]: ...
    
    @abstractmethod
    async def generate_text(self, request: TextGenerationRequest) -> TextGenerationResponse: ...
    
    @abstractmethod
    async def generate_text_stream(self, request: TextGenerationRequest) -> AsyncIterator[str]: ...
    
    @abstractmethod
    async def text_to_speech(self, request: TTSRequest) -> bytes: ...
    
    @abstractmethod
    async def generate_video(self, request: VideoGenerationRequest) -> VideoGenerationResponse: ...
    
    @abstractmethod
    async def generate_image(self, request: ImageGenerationRequest) -> ImageGenerationResponse: ...
    
    @abstractmethod
    async def create_embeddings(self, request: EmbeddingRequest) -> EmbeddingResponse: ...
    
    @abstractmethod
    async def transcribe_audio(self, request: TranscriptionRequest) -> TranscriptionResponse: ...
    
    @abstractmethod
    async def health_check(self) -> HealthStatus: ...
    
    def get_cost_summary(self) -> CostSummary: ...
```

### 2.2 Provider Implementierungen (Priorität)

| Provider | Status | Capabilities | Config |
|----------|--------|--------------|--------|
| **NVIDIA NIM** | 🟡 Exists (nvidia_nim.py) | Text, TTS, Video, Embeddings | `NVIDIA_API_KEY`, `NIM_ENDPOINT` |
| **Groq** | 🔴 TODO | Text (Ultra-fast Llama) | `GROQ_API_KEY` |
| **Google Gemini** | 🔴 TODO | Text, Vision, Code | `GEMINI_API_KEY` |
| **Antigravity** | 🔴 TODO | Text, Reasoning | `ANTIGRAVITY_API_KEY` |
| **Kilo** | 🔴 TODO | Text, Code | `KILO_API_KEY` |
| **Mistral** | 🔴 TODO | Text, Code, Embeddings | `MISTRAL_API_KEY` |
| **OpenRouter** | 🔴 TODO | Aggregator (100+ Models) | `OPENROUTER_API_KEY` |
| **OpenCode Zen** | 🔴 TODO | Code Generation | `OPENCODE_API_KEY` |
| **Cloudflare Workers AI** | 🔴 TODO | Text, Image, Embeddings | `CF_ACCOUNT_ID`, `CF_API_TOKEN` |
| **Hugging Face** | 🔴 TODO | Inference API, Spaces | `HF_TOKEN` |
| **OmniRoute** | 🔴 TODO | Smart Router | `OMNIROUTE_API_KEY` |
| **LM Studio** | 🔴 TODO | Local GGUF Models | `LM_STUDIO_URL` (default localhost:1234) |
| **Ollama** | 🔴 TODO | Local Models | `OLLAMA_URL` (default localhost:11434) |
| **llama.cpp** | 🔴 TODO | Local Server | `LLAMA_CPP_URL` |
| **ComfyUI** | 🔴 TODO | Local Image/Video Gen | `COMFYUI_URL` (default localhost:8188) |

### 2.3 Secure Credential Storage (Windows DPAPI)

```python
# scripts/providers/credential_manager.py
import os
import json
from pathlib import Path
from typing import Optional, Dict
import keyring
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

class SecureCredentialManager:
    """
    Windows: DPAPI via keyring (Credential Manager)
    Linux/macOS: keyring (Secret Service / Keychain)
    Fallback: Fernet-verschlüsselte Datei mit PBKDF2-abgeleitetem Key
    """
    
    def __init__(self, app_name: str = "FacelessStudioAI"):
        self.app_name = app_name
        self._fernet = None
        self._init_fallback()
    
    def _init_fallback(self):
        """Initialisiert Fernet-Fallback für Systeme ohne keyring Backend"""
        salt = b'faceless_studio_ai_salt_v1'  # Static salt für deterministischen Key
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        # Key aus Machine-spezifischem Material (MachineGuid + User SID)
        import platform
        machine_id = platform.node().encode() + os.getlogin().encode()
        key = base64.urlsafe_b64encode(kdf.derive(machine_id))
        self._fernet = Fernet(key)
        self._fallback_path = Path.home() / ".faceless_studio_ai" / "credentials.enc"
        self._fallback_path.parent.mkdir(exist_ok=True)
    
    def store(self, provider: str, credentials: Dict[str, str]) -> bool:
        """Speichert Credentials sicher"""
        data = json.dumps(credentials).encode()
        try:
            # Versuche keyring (Windows Credential Manager)
            keyring.set_password(self.app_name, provider, json.dumps(credentials))
            return True
        except Exception:
            # Fallback: Fernet-Datei
            try:
                encrypted = self._fernet.encrypt(data)
                self._fallback_path.write_bytes(encrypted)
                return True
            except Exception as e:
                print(f"Credential storage failed: {e}")
                return False
    
    def retrieve(self, provider: str) -> Optional[Dict[str, str]]:
        """Lädt Credentials"""
        try:
            data = keyring.get_password(self.app_name, provider)
            if data:
                return json.loads(data)
        except Exception:
            pass
        try:
            if self._fallback_path.exists():
                encrypted = self._fallback_path.read_bytes()
                data = self._fernet.decrypt(encrypted)
                return json.loads(data)
        except Exception:
            pass
        return None
    
    def delete(self, provider: str) -> bool:
        try:
            keyring.delete_password(self.app_name, provider)
            return True
        except Exception:
            try:
                if self._fallback_path.exists():
                    self._fallback_path.unlink()
                    return True
            except Exception:
                pass
        return False
    
    def list_providers(self) -> List[str]:
        """Listet alle gespeicherten Provider"""
        providers = []
        try:
            # keyring hat keine list-Funktion, wir scannen Fallback
            if self._fallback_path.exists():
                data = json.loads(self._fernet.decrypt(self._fallback_path.read_bytes()))
                providers.append("fallback")
        except Exception:
            pass
        return providers
```

### 2.4 Provider Settings UI (Remotion Studio Panel)

```typescript
// src/studio/ProviderSettingsPanel.tsx
import { useState, useEffect } from 'react';
import { ProviderRegistry, ProviderType, ModelInfo } from '../providers/registry';

export const ProviderSettingsPanel: React.FC = () => {
  const [providers, setProviders] = useState<ProviderStatus[]>([]);
  const [selectedProvider, setSelectedProvider] = useState<ProviderType | null>(null);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<string>('');
  const [credentials, setCredentials] = useState<Record<string, string>>({});
  
  // Load saved credentials on mount (masked)
  // Test connection button
  // Model discovery after successful auth
  // Save to secure storage
  // Cost summary per provider
  
  return (
    <div className="provider-settings">
      <h2>AI Provider Hub</h2>
      <ProviderList providers={providers} onSelect={setSelectedProvider} />
      {selectedProvider && (
        <ProviderDetail 
          provider={selectedProvider}
          models={models}
          credentials={credentials}
          onCredentialsChange={setCredentials}
          onTestConnection={handleTestConnection}
          onSave={handleSave}
          testing={testing}
          testResult={testResult}
        />
      )}
    </div>
  );
};
```

---

## 3. Adaptives Routing & Kostenoptimierung

### 3.1 Semantic Router

```python
# scripts/providers/router.py
from dataclasses import dataclass
from typing import List, Dict, Optional
import numpy as np
from sentence_transformers import SentenceTransformer

@dataclass
class RoutingRule:
    name: str
    condition: str  # Natural language description
    embedding: np.ndarray
    preferred_providers: List[ProviderType]
    required_capabilities: List[ModelCapability]
    max_cost_per_1k: float
    min_quality_score: float
    priority: int  # Higher = more specific

class SemanticRouter:
    def __init__(self):
        self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
        self.rules: List[RoutingRule] = self._load_default_rules()
        self.provider_registry = ProviderRegistry()
    
    def _load_default_rules(self) -> List[RoutingRule]:
        rules = [
            RoutingRule(
                name="code_generation",
                condition="Generate code, write functions, implement algorithms, debug programming",
                embedding=None,  # Computed on first use
                preferred_providers=[ProviderType.GROQ, ProviderType.OPENCODE_ZEN, ProviderType.LM_STUDIO],
                required_capabilities=[ModelCapability.CODE_GENERATION],
                max_cost_per_1k=0.001,
                min_quality_score=0.85,
                priority=10
            ),
            RoutingRule(
                name="creative_writing",
                condition="Write scripts, stories, marketing copy, creative content, video narration",
                embedding=None,
                preferred_providers=[ProviderType.NVIDIA_NIM, ProviderType.GEMINI, ProviderType.OPENROUTER],
                required_capabilities=[ModelCapability.TEXT_GENERATION],
                max_cost_per_1k=0.003,
                min_quality_score=0.9,
                priority=10
            ),
            RoutingRule(
                name="reasoning_analysis",
                condition="Complex reasoning, multi-step analysis, logical deduction, research synthesis",
                embedding=None,
                preferred_providers=[ProviderType.NVIDIA_NIM, ProviderType.ANTIGRAVITY, ProviderType.KILO],
                required_capabilities=[ModelCapability.REASONING],
                max_cost_per_1k=0.005,
                min_quality_score=0.9,
                priority=10
            ),
            RoutingRule(
                name="tts_high_quality",
                condition="Text to speech, voiceover, narration, character voices",
                embedding=None,
                preferred_providers=[ProviderType.NVIDIA_NIM, ProviderType.LM_STUDIO],
                required_capabilities=[ModelCapability.TTS],
                max_cost_per_1k=0.01,
                min_quality_score=0.85,
                priority=10
            ),
            RoutingRule(
                name="video_generation",
                condition="Generate video clips, image to video, text to video, b-roll",
                embedding=None,
                preferred_providers=[ProviderType.NVIDIA_NIM, ProviderType.COMFYUI],
                required_capabilities=[ModelCapability.VIDEO_GENERATION],
                max_cost_per_1k=0.05,
                min_quality_score=0.8,
                priority=10
            ),
            RoutingRule(
                name="embeddings_retrieval",
                condition="Create embeddings for search, RAG, similarity, clustering",
                embedding=None,
                preferred_providers=[ProviderType.NVIDIA_NIM, ProviderType.HUGGING_FACE, ProviderType.OLLAMA],
                required_capabilities=[ModelCapability.EMBEDDINGS],
                max_cost_per_1k=0.0005,
                min_quality_score=0.8,
                priority=10
            ),
            RoutingRule(
                name="local_only_privacy",
                condition="Private data, offline mode, no cloud API calls, sensitive content",
                embedding=None,
                preferred_providers=[ProviderType.LM_STUDIO, ProviderType.OLLAMA, ProviderType.LLAMA_CPP],
                required_capabilities=[ModelCapability.TEXT_GENERATION],
                max_cost_per_1k=0.0,
                min_quality_score=0.7,
                priority=20  # Highest priority for privacy
            ),
            RoutingRule(
                name="cost_optimized",
                condition="Default fallback, optimize for lowest cost acceptable quality",
                embedding=None,
                preferred_providers=[ProviderType.GROQ, ProviderType.OLLAMA, ProviderType.CLOUDFLARE_WORKERS_AI],
                required_capabilities=[ModelCapability.TEXT_GENERATION],
                max_cost_per_1k=0.0005,
                min_quality_score=0.75,
                priority=1
            ),
        ]
        # Compute embeddings
        for rule in rules:
            rule.embedding = self.encoder.encode(rule.condition)
        return rules
    
    async def route(self, prompt: str, context: RoutingContext) -> RoutingDecision:
        """
        1. Encode prompt
        2. Score against rules (cosine similarity)
        3. Filter providers by capabilities, cost, quality, availability
        4. Apply hardware constraints (VRAM, local vs cloud)
        5. Return ranked provider list with model selection
        """
        prompt_embedding = self.encoder.encode(prompt)
        
        scored_rules = []
        for rule in self.rules:
            similarity = np.dot(prompt_embedding, rule.embedding) / (
                np.linalg.norm(prompt_embedding) * np.linalg.norm(rule.embedding)
            )
            # Boost by priority
            score = similarity * (1 + rule.priority * 0.1)
            scored_rules.append((score, rule))
        
        scored_rules.sort(key=lambda x: x[0], reverse=True)
        
        # Get available providers
        health = await self.provider_registry.health_check_all()
        available = {p: h for p, h in health.items() if h.get('status') == 'healthy'}
        
        # Select best provider per rule
        decisions = []
        for score, rule in scored_rules[:3]:  # Top 3 rules
            for provider_type in rule.preferred_providers:
                if provider_type.value in available:
                    models = await self.provider_registry.get(provider_type).list_models()
                    suitable = [m for m in models 
                              if all(c in m.capabilities for c in rule.required_capabilities)
                              and m.cost_per_1k_input <= rule.max_cost_per_1k
                              and m.quality_score >= rule.min_quality_score]
                    if suitable:
                        best_model = max(suitable, key=lambda m: m.quality_score / max(m.cost_per_1k_input, 0.0001))
                        decisions.append(RoutingDecision(
                            provider=provider_type,
                            model=best_model,
                            rule_matched=rule.name,
                            confidence=score,
                            estimated_cost=best_model.cost_per_1k_input
                        ))
        
        return decisions[0] if decisions else self._fallback_decision()
```

### 3.2 Cost Tracking & Budgeting

```python
# scripts/providers/budget_manager.py
@dataclass
class BudgetConfig:
    daily_limit_usd: float = 10.0
    monthly_limit_usd: float = 100.0
    per_project_limit_usd: float = 5.0
    alert_threshold_pct: float = 0.8
    hard_stop_threshold_pct: float = 0.95

class BudgetManager:
    def __init__(self, config: BudgetConfig, db_path: str = "data/budget.db"):
        self.config = config
        self.db = SQLiteBudgetDB(db_path)
    
    async def can_afford(self, estimated_cost: float, project_id: str) -> Tuple[bool, str]:
        daily_spent = await self.db.get_spent_today()
        monthly_spent = await self.db.get_spent_this_month()
        project_spent = await self.db.get_spent_project(project_id)
        
        if daily_spent + estimated_cost > self.config.daily_limit_usd:
            return False, f"Daily budget exceeded (${daily_spent:.2f}/${self.config.daily_limit_usd:.2f})"
        if monthly_spent + estimated_cost > self.config.monthly_limit_usd:
            return False, f"Monthly budget exceeded (${monthly_spent:.2f}/${self.config.monthly_limit_usd:.2f})"
        if project_spent + estimated_cost > self.config.per_project_limit_usd:
            return False, f"Project budget exceeded (${project_spent:.2f}/${self.config.per_project_limit_usd:.2f})"
        
        # Warning
        if (daily_spent + estimated_cost) / self.config.daily_limit_usd > self.config.alert_threshold_pct:
            return True, f"WARNING: Daily budget at {(daily_spent + estimated_cost) / self.config.daily_limit_usd * 100:.0f}%"
        
        return True, "OK"
    
    async def record_spend(self, project_id: str, provider: str, model: str, 
                          tokens: int, cost: float, task_type: str):
        await self.db.record(project_id, provider, model, tokens, cost, task_type)
```

---

## 4. Multi-Agenten Produktions-Engine

### 4.1 Agent Rollen & Verantwortlichkeiten

```python
# scripts/agents/__init__.py
from enum import Enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod
import asyncio
import uuid

class AgentRole(str, Enum):
    PLANNER = "planner"           # Zerlegt Prompt in Tasks, erstellt Production Plan
    RESEARCHER = "researcher"     # GitHub, Web, Papers, Docs recherchieren
    WRITER = "writer"             # Script, Voiceover, Captions, Metadata
    DIRECTOR = "director"         # Shot-List, Scene Graph, Style-DNA Application
    EDITOR = "editor"             # Remotion Composition, Timing, Transitions
    QA = "qa"                     # Quality Gates, Validation, Auto-Fix
    PUBLISHER = "publisher"       # Export, Upload, Metadata, Thumbnails

@dataclass
class AgentTask:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    role: AgentRole
    name: str
    description: str
    input_data: Dict[str, Any]
    output_schema: Dict[str, Any]
    dependencies: List[str] = field(default_factory=list)  # Task IDs
    assigned_provider: Optional[str] = None
    assigned_model: Optional[str] = None
    status: str = "pending"  # pending, running, completed, failed
    result: Optional[Dict] = None
    error: Optional[str] = None
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    cost: float = 0.0

@dataclass
class ProductionPlan:
    project_id: str
    user_prompt: str
    style_dna: Optional[StyleDNA] = None
    reference_video: Optional[str] = None
    tasks: List[AgentTask] = field(default_factory=list)
    budget_usd: float = 5.0
    deadline_seconds: int = 300
    created_at: float = field(default_factory=time.time)

class BaseAgent(ABC):
    def __init__(self, role: AgentRole, provider_registry: ProviderRegistry, 
                 router: SemanticRouter, budget: BudgetManager):
        self.role = role
        self.registry = provider_registry
        self.router = router
        self.budget = budget
    
    @abstractmethod
    async def execute(self, task: AgentTask, context: Dict) -> Dict: ...
    
    async def _call_llm(self, prompt: str, capabilities: List[ModelCapability], 
                       context: Dict) -> str:
        decision = await self.router.route(prompt, RoutingContext(
            project_id=context.get('project_id'),
            task_type=self.role.value,
            prefer_local=context.get('prefer_local', False),
            max_cost=context.get('max_cost', 0.01)
        ))
        
        can_afford, msg = await self.budget.can_afford(decision.estimated_cost, context['project_id'])
        if not can_afford:
            raise BudgetExceededError(msg)
        
        provider = self.registry.get(decision.provider)
        response = await provider.generate_text(
            model=decision.model.id,
            prompt=prompt,
            system_prompt=self._get_system_prompt(),
            max_tokens=decision.model.max_tokens
        )
        
        await self.budget.record_spend(
            context['project_id'], decision.provider.value, decision.model.id,
            response['usage']['total_tokens'], response['cost'], self.role.value
        )
        
        return response['content']
```

### 4.2 Planner Agent

```python
# scripts/agents/planner.py
class PlannerAgent(BaseAgent):
    def __init__(self, *args, **kwargs):
        super().__init__(AgentRole.PLANNER, *args, **kwargs)
    
    def _get_system_prompt(self) -> str:
        return """Du bist der PLANNER Agent für Faceless Studio AI.
Zerlege den User-Prompt in eine sequenzielle Task-Liste für die Video-Produktion.

OUTPUT FORMAT (JSON):
{
  "tasks": [
    {"role": "researcher", "name": "github_research", "description": "Find top 5 AI repos for topic X", "dependencies": []},
    {"role": "writer", "name": "script_generation", "description": "Write 60s voiceover script from research", "dependencies": ["github_research"]},
    {"role": "director", "name": "shot_list", "description": "Create shot list with timing, b-roll, character cues", "dependencies": ["script_generation"]},
    {"role": "editor", "name": "remotion_composition", "description": "Generate Remotion composition code", "dependencies": ["shot_list"]},
    {"role": "qa", "name": "quality_gates", "description": "Run quality validation on rendered video", "dependencies": ["remotion_composition"]},
    {"role": "publisher", "name": "export_upload", "description": "Export final video, generate metadata", "dependencies": ["quality_gates"]}
  ],
  "estimated_cost_usd": 0.50,
  "estimated_duration_sec": 180
}"""

    async def execute(self, task: AgentTask, context: Dict) -> Dict:
        user_prompt = task.input_data.get('prompt', '')
        style_dna = task.input_data.get('style_dna')
        reference_video = task.input_data.get('reference_video')
        
        prompt = f"""User Request: {user_prompt}
        
Style DNA: {json.dumps(style_dna) if style_dna else 'None - use defaults'}
Reference Video: {reference_video or 'None'}

Create a production plan for a 60-second vertical video (1080x1920, 30fps).
Include: Research → Script → Shot List → Remotion Composition → QA → Export.
Consider budget limit: ${context.get('budget', 5.00)}"""
        
        response = await self._call_llm(prompt, [ModelCapability.REASONING, ModelCapability.CODE_GENERATION], context)
        
        plan = json.loads(response)
        return {"plan": plan}
```

### 4.3 Director Agent (Style-DNA Application)

```python
# scripts/agents/director.py
class DirectorAgent(BaseAgent):
    def __init__(self, *args, **kwargs):
        super().__init__(AgentRole.DIRECTOR, *args, **kwargs)
    
    def _get_system_prompt(self) -> str:
        return """Du bist der DIRECTOR Agent. Erstelle eine detaillierte Shot-Liste und Scene-Graph
basierend auf Script, Style-DNA und Reference-Video Analyse.

APPLY STYLE DNA:
- Colors → Background gradients, text colors, accent colors
- Typography → Font choices, sizes, animation styles, caption positioning
- Motion → Cut frequency, transition types, camera velocity, pacing
- Audio → Voice profile, music genre/BPM/key, SFX triggers, ducking settings
- Composition → Safe zones, rule of thirds, negative space, logo placement
- Brand → Intro/outro templates, watermark, character integration rules

OUTPUT: JSON Shot List matching VIDEO.md Scene Graph format."""

    async def execute(self, task: AgentTask, context: Dict) -> Dict:
        script = task.input_data.get('script', '')
        style_dna = task.input_data.get('style_dna', {})
        reference_analysis = task.input_data.get('reference_analysis', {})
        
        prompt = f"""Script: {script}
Style DNA: {json.dumps(style_dna, indent=2)}
Reference Analysis: {json.dumps(reference_analysis, indent=2)}

Create a 60-second vertical video shot list (1080x1920, 30fps, 1800 frames).
Apply Style DNA to every scene decision.
Output as VIDEO.md Scene Graph format."""
        
        response = await self._call_llm(prompt, [ModelCapability.REASONING], context)
        return {"shot_list": json.loads(response)}
```

---

## 5. Hardware-bewusstes Scheduling

### 5.1 System Profiler

```python
# scripts/scheduler/hardware_profiler.py
import psutil
import GPUtil
import platform
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class HardwareProfile:
    cpu_cores: int
    cpu_threads: int
    cpu_freq_max_mhz: float
    ram_total_gb: float
    ram_available_gb: float
    gpus: List[GPUInfo]
    disk_type: str  # nvme, ssd, hdd
    disk_free_gb: float
    os: str
    thermal_state: str  # normal, warm, hot, throttling

@dataclass
class GPUInfo:
    id: int
    name: str
    vram_total_gb: float
    vram_free_gb: float
    driver_version: str
    cuda_version: str
    compute_capability: str
    temperature_c: float
    power_draw_w: float
    power_limit_w: float

class HardwareProfiler:
    @staticmethod
    def profile() -> HardwareProfile:
        # CPU
        cpu_cores = psutil.cpu_count(logical=False)
        cpu_threads = psutil.cpu_count(logical=True)
        cpu_freq = psutil.cpu_freq()
        
        # RAM
        ram = psutil.virtual_memory()
        
        # GPU
        gpus = []
        try:
            for gpu in GPUtil.getGPUs():
                gpus.append(GPUInfo(
                    id=gpu.id,
                    name=gpu.name,
                    vram_total_gb=gpu.memoryTotal / 1024,
                    vram_free_gb=(gpu.memoryTotal - gpu.memoryUsed) / 1024,
                    driver_version="",  # Would need nvidia-ml-py
                    cuda_version="",
                    compute_capability="",
                    temperature_c=gpu.temperature,
                    power_draw_w=0,
                    power_limit_w=0
                ))
        except Exception:
            pass
        
        # Disk
        disk = psutil.disk_usage('/')
        disk_type = "nvme" if "nvme" in platform.platform().lower() else "ssd"
        
        return HardwareProfile(
            cpu_cores=cpu_cores,
            cpu_threads=cpu_threads,
            cpu_freq_max_mhz=cpu_freq.max if cpu_freq else 0,
            ram_total_gb=ram.total / (1024**3),
            ram_available_gb=ram.available / (1024**3),
            gpus=gpus,
            disk_type=disk_type,
            disk_free_gb=disk.free / (1024**3),
            os=platform.system(),
            thermal_state=HardwareProfiler._get_thermal_state(gpus)
        )
    
    @staticmethod
    def _get_thermal_state(gpus: List[GPUInfo]) -> str:
        if not gpus:
            return "normal"
        max_temp = max(g.temperature_c for g in gpus)
        if max_temp > 85:
            return "throttling"
        elif max_temp > 75:
            return "hot"
        elif max_temp > 65:
            return "warm"
        return "normal"
```

### 5.2 Task Scheduler mit Affinität

```python
# scripts/scheduler/task_scheduler.py
from dataclasses import dataclass
from typing import Dict, List, Optional
import asyncio
from collections import defaultdict

@dataclass
class ResourceRequirements:
    cpu_cores: float = 1.0
    ram_gb: float = 2.0
    vram_gb: float = 0.0
    gpu_required: bool = False
    prefer_local: bool = False
    max_parallel: int = 1

@dataclass
class ScheduledTask:
    task: AgentTask
    requirements: ResourceRequirements
    assigned_gpu: Optional[int] = None
    priority: int = 0

class HardwareAwareScheduler:
    def __init__(self, profile: HardwareProfile):
        self.profile = profile
        self.running_tasks: Dict[str, ScheduledTask] = {}
        self.task_queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self.resource_locks: Dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)  # Per GPU
    
    def can_schedule(self, requirements: ResourceRequirements) -> Tuple[bool, str]:
        # Check CPU
        used_cores = sum(t.requirements.cpu_cores for t in self.running_tasks.values())
        if used_cores + requirements.cpu_cores > self.profile.cpu_threads * 0.8:
            return False, f"CPU cores exhausted ({used_cores:.1f}/{self.profile.cpu_threads * 0.8:.1f})"
        
        # Check RAM
        used_ram = sum(t.requirements.ram_gb for t in self.running_tasks.values())
        if used_ram + requirements.ram_gb > self.profile.ram_available_gb * 0.8:
            return False, f"RAM exhausted ({used_ram:.1f}/{self.profile.ram_available_gb * 0.8:.1f} GB)"
        
        # Check GPU/VRAM
        if requirements.gpu_required or requirements.vram_gb > 0:
            if not self.profile.gpus:
                return False, "No GPU available"
            
            # Find GPU with enough VRAM
            for gpu in self.profile.gpus:
                if gpu.vram_free_gb >= requirements.vram_gb * 1.2:  # 20% buffer
                    if gpu.temperature_c < 80:  # Not throttling
                        return True, f"GPU {gpu.id} available ({gpu.vram_free_gb:.1f} GB free)"
            
            return False, f"No GPU with {requirements.vram_gb} GB VRAM (need 20% buffer)"
        
        return True, "OK"
    
    async def schedule(self, task: AgentTask, requirements: ResourceRequirements) -> ScheduledTask:
        # Wait for resources
        while True:
            can, msg = self.can_schedule(requirements)
            if can:
                break
            await asyncio.sleep(5)  # Check every 5 seconds
        
        # Assign GPU if needed
        assigned_gpu = None
        if requirements.gpu_required or requirements.vram_gb > 0:
            for gpu in self.profile.gpus:
                if gpu.vram_free_gb >= requirements.vram_gb * 1.2 and gpu.temperature_c < 80:
                    assigned_gpu = gpu.id
                    break
        
        scheduled = ScheduledTask(task=task, requirements=requirements, assigned_gpu=assigned_gpu)
        self.running_tasks[task.id] = scheduled
        
        return scheduled
    
    def release(self, task_id: str):
        if task_id in self.running_tasks:
            del self.running_tasks[task_id]
```

---

## 6. Interaktive Director-Modi

### 6.1 Mode Definitions

```python
# scripts/director/modes.py
from enum import Enum
from dataclasses import dataclass
from typing import Callable, Optional, List, Dict

class DirectorMode(str, Enum):
    AUTONOMOUS = "autonomous"       # Full auto: Prompt → Video, no interaction
    SUPERVISED = "supervised"       # Auto with checkpoints: User approves each stage
    COLLABORATIVE = "collaborative" # Real-time co-editing: User + AI iterate together
    MANUAL = "manual"               # User drives: AI assists only on command

@dataclass
class Checkpoint:
    stage: str
    name: str
    description: str
    artifact: Dict  # Preview data (script, shot_list, composition, render)
    auto_approve_after_sec: int = 300  # Auto-approve after 5 min
    required: bool = True

@dataclass
class DirectorSession:
    mode: DirectorMode
    project_id: str
    checkpoints: List[Checkpoint]
    current_checkpoint: int = 0
    user_inputs: Dict[str, Any] = field(default_factory=dict)
    on_checkpoint: Optional[Callable] = None
    on_user_action: Optional[Callable] = None
```

### 6.2 Supervised Mode Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    SUPERVISED MODE FLOW                      │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. PLANNER    →  [CHECKPOINT]  →  User: Approve/Edit Plan  │
│  2. RESEARCHER →  [CHECKPOINT]  →  User: Review Sources      │
│  3. WRITER     →  [CHECKPOINT]  →  User: Edit Script         │
│  4. DIRECTOR   →  [CHECKPOINT]  →  User: Adjust Shot List    │
│  5. EDITOR     →  [CHECKPOINT]  →  User: Preview Composition │
│  6. QA         →  [CHECKPOINT]  →  User: Review Quality      │
│  7. PUBLISHER  →  [CHECKPOINT]  →  User: Confirm Export      │
│                                                              │
│  Each checkpoint:                                            │
│  - Shows diff vs previous version                            │
│  - Allows natural language edits ("Make intro faster")       │
│  - "Approve All Remaining" button for power users            │
│  - Auto-advance after timeout (configurable)                 │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 6.3 Collaborative Mode (Real-time)

```typescript
// src/studio/CollaborativeDirector.tsx
import { useState, useEffect } from 'react';
import { YDoc, YText, YMap } from 'yjs';
import { WebsocketProvider } from 'y-websocket';

interface CollaborativeState {
  script: YText;
  shotList: YMap<any>;
  composition: YMap<any>;
  comments: YMap<Comment[]>;
  cursor: Map<string, CursorPosition>;  // Other users' cursors
}

export const CollaborativeDirector: React.FC<{projectId: string}> = ({projectId}) => {
  const [ydoc] = useState(() => new YDoc());
  const [provider, setProvider] = useState<WebsocketProvider>();
  const [connected, setConnected] = useState(false);
  const [users, setUsers] = useState<Map<string, UserInfo>>(new Map());
  
  useEffect(() => {
    const wsProvider = new WebsocketProvider(
      'wss://collab.faceless-studio.ai',
      projectId,
      ydoc
    );
    wsProvider.on('status', ({status}) => setConnected(status === 'connected'));
    wsProvider.awareness.on('change', () => {
      const states = Array.from(wsProvider.awareness.getStates().entries());
      setUsers(new Map(states.map(([id, state]) => [id, state.user])));
    });
    setProvider(wsProvider);
    return () => wsProvider.destroy();
  }, [projectId]);
  
  // Shared editing: Script, Shot List, Remotion Composition
  // Real-time cursors, selections, comments
  // AI Agent as "collaborator" that responds to @mentions
  // Version history with branching
  
  return (
    <div className="collaborative-director">
      <ConnectionStatus connected={connected} users={users} />
      <ScriptEditor ytext={ydoc.getText('script')} />
      <ShotListEditor ymap={ydoc.getMap('shotList')} />
      <CompositionPreview ymap={ydoc.getMap('composition')} />
      <CommentSidebar ymap={ydoc.getMap('comments')} />
      <AICollaboratorPanel onMention={handleAIMention} />
    </div>
  );
};
```

---

## 7. Open-Source Integrationen

### 7.1 Google Flow Integration

```python
# scripts/integrations/google_flow.py
"""
Google Flow Character Video Generation
Manifest v2.0 Format für Sascha Character
"""

@dataclass
class FlowManifest:
    version: str = "2.0"
    character: CharacterConfig = None
    scenes: List[FlowScene] = field(default_factory=list)
    global_settings: GlobalSettings = None

@dataclass
class CharacterConfig:
    id: str
    name: str
    reference_image: str
    voice_profile: str
    lip_sync_model: str = "wav2lip_gan"
    static_camera_only: bool = True  # Per Spec: No zoom, no dolly

@dataclass
class FlowScene:
    id: str
    type: str  # hook, intro, explain, broll_terminal, outro
    prompt: str
    duration_sec: float
    camera: CameraConfig
    character_action: str  # speaking, listening, gesturing, idle
    background: str
    audio_track: str

@dataclass
class CameraConfig:
    position: List[float]  # [x, y, z]
    rotation: List[float]  # [pitch, yaw, roll]
    fov: float = 50
    static: bool = True

class GoogleFlowIntegrator:
    def __init__(self, flow_dir: str = "integrations/google-flow"):
        self.flow_dir = Path(flow_dir)
        self.manifest_path = self.flow_dir / "flow_sample_manifest.json"
    
    async def generate_character_clips(self, manifest: FlowManifest, 
                                       output_dir: str) -> List[ClipResult]:
        """
        1. Parse Manifest
        2. For each scene: Call Google Flow API (or local fallback)
        3. Apply Lip-Sync (Wav2Lip / SadTalker)
        4. Output: MP4 clips with alpha channel for Remotion
        5. Generate Remotion-compatible metadata
        """
    
    async def import_to_remotion(self, clips: List[ClipResult], 
                                 composition: RemotionComposition) -> RemotionComposition:
        """Inject character clips into Remotion composition as <Video> components"""
```

### 7.2 Cap (Screen Capture) Integration

```python
# scripts/integrations/cap_capture.py
"""
Cap - High-performance screen capture for terminal recordings, 
code demos, UI walkthroughs
"""

class CapCapture:
    def __init__(self, cap_path: str = "cap"):
        self.cap_path = cap_path
    
    async def capture_terminal_session(self, commands: List[str], 
                                       output_path: str,
                                       resolution: Tuple[int, int] = (1920, 1080),
                                       fps: int = 30) -> CaptureResult:
        """
        1. Start terminal (Windows Terminal / PowerShell)
        2. Execute commands with realistic typing simulation
        3. Capture via Cap (hardware accelerated)
        4. Output: WebM/MP4 with transparency support
        """
    
    async def capture_code_editor(self, file_path: str, actions: List[EditorAction],
                                  output_path: str) -> CaptureResult:
        """Capture VS Code / editor interactions for code walkthroughs"""
    
    async def capture_browser_flow(self, url: str, actions: List[BrowserAction],
                                   output_path: str) -> CaptureResult:
        """Capture browser interactions (alternative to Playwright for smoother video)"""
```

### 7.3 REA-Video Capsule Cinema Pipeline

```python
# scripts/integrations/rea_capsule.py
"""
REA-Video Capsule Cinema: Reference → Analysis → Remake → Capsule
"""

class REACapsulePipeline:
    def __init__(self, rea_video_path: str = "./rea-video"):
        self.rea_path = Path(rea_video_path)
    
    async def reference_to_capsule(self, reference_video: str, 
                                   output_dir: str) -> CapsuleResult:
        """
        Pipeline:
        1. capsule_cinema/analyze.py → VIDEO.md + Style DNA
        2. run_remake.py → Remotion Template from Style DNA
        3. to_capsule.py → Reusable Capsule (JSON + Assets)
        """
    
    async def capsule_to_production(self, capsule: CapsuleResult, 
                                    new_content: ContentPackage) -> ProductionResult:
        """
        Apply capsule template to new content:
        - New script → Auto-timed to capsule pacing
        - New repos → Auto-fitted to capsule repo-card layout
        - New character → Auto-rigged to capsule character slots
        """
```

---

## 8. Medien-Generierung (Unified Interface)

### 8.1 Media Generation Registry

```python
# scripts/media/generator.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, AsyncIterator
import asyncio

class MediaType(str, Enum):
    TTS = "tts"
    MUSIC = "music"
    SFX = "sfx"
    VIDEO = "video"
    IMAGE = "image"
    AVATAR = "avatar"
    MOTION_CAPTURE = "motion_capture"

@dataclass
class MediaRequest:
    type: MediaType
    prompt: str
    parameters: Dict[str, Any]
    style_dna: Optional[StyleDNA] = None
    duration_sec: Optional[float] = None
    resolution: Optional[Tuple[int, int]] = None

@dataclass
class MediaResult:
    type: MediaType
    file_path: str
    metadata: Dict[str, Any]
    duration_sec: float
    cost: float
    provider: str
    model: str

class BaseMediaGenerator(ABC):
    @abstractmethod
    async def generate(self, request: MediaRequest) -> MediaResult: ...
    
    @abstractmethod
    async def generate_stream(self, request: MediaRequest) -> AsyncIterator[bytes]: ...
    
    @abstractmethod
    def supported_parameters(self) -> Dict[str, ParameterSchema]: ...

class MediaGeneratorRegistry:
    def __init__(self, provider_registry: ProviderRegistry):
        self.provider_registry = provider_registry
        self.generators: Dict[MediaType, List[BaseMediaGenerator]] = defaultdict(list)
    
    def register(self, media_type: MediaType, generator: BaseMediaGenerator):
        self.generators[media_type].append(generator)
    
    async def generate(self, request: MediaRequest) -> MediaResult:
        # Route to best generator based on style_dna, cost, quality
        generators = self.generators.get(request.type, [])
        if not generators:
            raise ValueError(f"No generator for {request.type}")
        
        # Select best generator (could use router)
        generator = generators[0]  # Simplified
        return await generator.generate(request)
```

### 8.2 Specific Generators

| Media Type | Cloud Providers | Local Providers | Output Format |
|------------|-----------------|-----------------|---------------|
| **TTS** | NVIDIA Riva/Parakeet, ElevenLabs, OpenAI TTS | Piper, Coqui TTS, Bark | WAV/MP3, 48kHz, mono/stereo |
| **Music** | Suno, Udio, Mubert | AudioLDM, MusicGen (ComfyUI) | WAV/MP3, 48kHz, stereo, loopable |
| **SFX** | ElevenLabs SFX, MyInstants | FoleySynthesis (local) | WAV/OGG, 48kHz, mono |
| **Video** | NVIDIA Omni, Runway Gen-3, Pika | ComfyUI (AnimateDiff, SVD), Stable Video Diffusion | MP4/WebM, H.264/VP9, alpha support |
| **Image** | DALL-E 3, Midjourney, Flux | SDXL, Flux (ComfyUI), Playground | PNG/JPG/WebP, up to 4K |
| **Avatar** | HeyGen, D-ID, Synthesia | SadTalker, Wav2Lip, GeneFace | MP4, 512x512+, alpha |
| **Motion** | Move.ai, Rokoko | MediaPipe, OpenPose, RTMPose | FBX/BVH/JSON, 30/60fps |

---

## 9. Pixel-Art Animation Pipeline

### 9.1 Aseprite → Remotion Workflow

```typescript
// src/pixel-art/PixelArtPipeline.ts
interface AsepriteProject {
  frames: AsepriteFrame[];
  layers: AsepriteLayer[];
  palette: string[];  // Hex colors
  frame_rate: number;
  width: number;
  height: number;
  tags: AsepriteTag[];  // Named frame ranges (idle, walk, attack)
}

interface AsepriteFrame {
  index: number;
  duration_ms: number;
  cels: AsepriteCel[];  // Layer content per frame
}

interface AsepriteCel {
  layer_index: number;
  image_data: Uint8Array;  // Raw pixel data
  position: {x: number, y: number};
  opacity: number;
}

class PixelArtPipeline {
  /**
   * 1. Parse .aseprite file (using aseprite-cli or Python script)
   * 2. Extract frames, palette, tags
   * 3. Generate Remotion composition with <Img> per frame
   * 4. Apply palette quantization (8-bit: 256 colors, 16-bit: 65536)
   * 5. Frame-perfect timing via Remotion's useCurrentFrame()
   * 6. Export as MP4/WebM with nearest-neighbor scaling
   */
  
  async function asepriteToRemotion(asepritePath: string, outputDir: string): Promise<RemotionComposition> {
    // Parse Aseprite
    const project = await parseAseprite(asepritePath);
    
    // Generate Remotion component
    const compositionCode = generatePixelArtComposition(project);
    
    // Write to src/pixel-art/generated/
    await writeFile(`${outputDir}/PixelArtAnimation.tsx`, compositionCode);
    
    return { componentName: 'PixelArtAnimation', duration: project.frames.length };
  }
  
  function generatePixelArtComposition(project: AsepriteProject): string {
    return `
import { useCurrentFrame, interpolate } from 'remotion';
import { staticFile } from 'remotion';

const frames = ${JSON.stringify(project.frames.map(f => ({
  image: f.cels.map(c => c.image_data),  // Would be saved as PNGs
  duration: f.duration_ms
})))};

export const PixelArtAnimation: React.FC = () => {
  const frame = useCurrentFrame();
  const fps = ${project.frame_rate};
  const totalFrames = frames.length;
  
  // Frame-perfect: each frame lasts exact duration
  const frameIndex = Math.floor(frame * fps / 1000 * ${project.frame_rate}) % totalFrames;
  const currentFrame = frames[frameIndex];
  
  return (
    <div style={{
      width: ${project.width},
      height: ${project.height},
      imageRendering: 'pixelated',  // CRITICAL: nearest-neighbor
      transform: 'scale(4)'  // Upscale for HD output
    }}>
      <img 
        src={staticFile(currentFrame.image)} 
        style={{width: '100%', height: '100%', imageRendering: 'pixelated'}}
      />
    </div>
  );
};`;
  }
}
```

### 9.2 Palette Management

```python
# scripts/pixel_art/palette_manager.py
from dataclasses import dataclass
from typing import List, Dict, Tuple
import numpy as np
from PIL import Image

@dataclass
class Palette:
    name: str
    colors: List[str]  # Hex
    bit_depth: int  # 8 or 16
    transparency_index: Optional[int] = None

CLASSIC_PALETTES = {
    "pico8": Palette("PICO-8", [
        "#000000", "#1D2B53", "#7E2553", "#008751",
        "#AB5236", "#5F574F", "#C2C3C7", "#FFF1E8",
        "#FF004D", "#FFA300", "#FFEC27", "#00E436",
        "#29ADFF", "#83769C", "#FF77A8", "#FFCCAA"
    ], 8),
    "gameboy": Palette("Game Boy", [
        "#0F380F", "#306230", "#8BAC0F", "#9BBC0F"
    ], 8),
    "nes": Palette("NES", [
        "#7C7C7C", "#0000FC", "#0000BC", "#4428BC",
        "#940084", "#A80020", "#A81000", "#881400",
        "#503000", "#007800", "#006800", "#005800",
        "#004058", "#000000", "#000000", "#000000"
    ], 8),
    "cga": Palette("CGA", [
        "#000000", "#0000AA", "#00AA00", "#00AAAA",
        "#AA0000", "#AA00AA", "#AA5500", "#AAAAAA",
        "#555555", "#5555FF", "#55FF55", "#55FFFF",
        "#FF5555", "#FF55FF", "#FFFF55", "#FFFFFF"
    ], 8),
}

class PaletteManager:
    @staticmethod
    def quantize_image(image: Image.Image, palette: Palette, 
                       dithering: bool = True) -> Image.Image:
        """Quantize image to palette with optional Floyd-Steinberg dithering"""
        palette_img = Image.new('P', (16, 16))
        palette_img.putpalette([int(c.lstrip('#')[i:i+2], 16) 
                               for c in palette.colors for i in (0, 2, 4)])
        return image.quantize(palette=palette_img, dither=Image.FLOYDSTEINBERG if dithering else Image.NONE)
    
    @staticmethod
    def extract_palette(image: Image.Image, num_colors: int = 256) -> Palette:
        """Extract dominant palette from image (median cut)"""
        small = image.resize((150, 150))
        quantized = small.quantize(colors=num_colors, method=Image.MEDIANCUT)
        palette = quantized.getpalette()
        colors = [f"#{palette[i]:02X}{palette[i+1]:02X}{palette[i+2]:02X}" 
                 for i in range(0, len(palette), 3)]
        return Palette("Extracted", colors[:num_colors], 8)
    
    @staticmethod
    def apply_palette_to_video(input_path: str, output_path: str, 
                               palette: Palette, scale: int = 4):
        """Apply palette quantization to video frames via FFmpeg"""
        # 1. Extract frames
        # 2. Quantize each frame
        # 3. Re-encode with nearest-neighbor scaling
        pass
```

---

## 10. Professionelles Audio/Video Editing

### 10.1 DAW-ähnliche Timeline (Remotion Extension)

```typescript
// src/editor/TimelineEditor.tsx
interface Track {
  id: string;
  name: string;
  type: 'audio' | 'video' | 'image' | 'text' | 'effect';
  clips: Clip[];
  volume: number;  // 0-1
  mute: boolean;
  solo: boolean;
  locked: boolean;
  effects: Effect[];
}

interface Clip {
  id: string;
  trackId: string;
  startFrame: number;
  endFrame: number;
  sourcePath: string;
  sourceInFrame: number;  // Trim start
  sourceOutFrame: number; // Trim end
  opacity: number;
  transform: Transform;  // position, scale, rotation
  keyframes: Keyframe[];
}

interface Keyframe {
  frame: number;
  property: string;
  value: any;
  easing: 'linear' | 'ease-in' | 'ease-out' | 'ease-in-out' | 'hold';
}

class TimelineEditor {
  // Multi-track timeline with:
  // - Razor tool (split clips)
  // - Selection tool (move, trim, ripple edit)
  // - Keyframe animation (position, scale, opacity, volume, effects)
  // - Audio waveforms (Web Audio API)
  // - Video thumbnails on clips
  // - Magnetic snapping
  // - Undo/Redo (Command pattern)
  // - Markers/Regions
  // - Nested sequences
}
```

### 10.2 Audio Processing Pipeline

```python
# scripts/audio/processor.py
import numpy as np
import librosa
import soundfile as sf
from dataclasses import dataclass
from typing import List, Optional
import pyloudnorm as pyln

@dataclass
class AudioTrack:
    path: str
    name: str
    type: str  # voiceover, music, sfx, ambience
    volume_db: float = 0.0
    pan: float = 0.0  # -1 to 1
    effects: List[AudioEffect] = field(default_factory=list)

@dataclass
class AudioEffect:
    type: str  # compressor, eq, limiter, reverb, delay, ducking
    params: Dict[str, float]
    enabled: bool = True

class AudioProcessor:
    TARGET_LOUDNESS_LUFS = -14.0  # YouTube/Streaming standard
    TRUE_PEAK_LIMIT_DB = -1.0
    SAMPLE_RATE = 48000
    
    def __init__(self):
        self.meter = pyln.Meter(self.SAMPLE_RATE)
    
    def mix_tracks(self, tracks: List[AudioTrack], output_path: str, 
                   duration_sec: float) -> MixResult:
        """
        1. Load all tracks, resample to 48kHz
        2. Apply per-track effects (EQ, Compression)
        3. Apply sidechain ducking (music under voiceover)
        4. Mix to stereo
        5. Measure integrated loudness (EBU R128)
        6. Apply gain to hit -14 LUFS
        7. True peak limiting to -1 dBTP
        8. Export WAV (for Remotion) + MP3 (for web)
        """
        # Load tracks
        mixed = np.zeros((int(duration_sec * self.SAMPLE_RATE), 2), dtype=np.float32)
        
        for track in tracks:
            audio, sr = sf.read(track.path)
            if sr != self.SAMPLE_RATE:
                audio = librosa.resample(audio.T, orig_sr=sr, target_sr=self.SAMPLE_RATE).T
            
            # Ensure stereo
            if audio.ndim == 1:
                audio = np.column_stack([audio, audio])
            
            # Trim/pad to duration
            target_samples = int(duration_sec * self.SAMPLE_RATE)
            if len(audio) > target_samples:
                audio = audio[:target_samples]
            else:
                audio = np.pad(audio, ((0, target_samples - len(audio)), (0, 0)))
            
            # Apply volume
            gain = 10 ** (track.volume_db / 20)
            audio *= gain
            
            # Apply pan
            if track.pan != 0:
                audio[:, 0] *= (1 - track.pan) if track.pan > 0 else 1
                audio[:, 1] *= (1 + track.pan) if track.pan < 0 else 1
            
            mixed += audio
        
        # Sidechain ducking: music under voiceover
        mixed = self._apply_ducking(mixed, tracks)
        
        # Master bus: Compressor + Limiter
        mixed = self._master_bus(mixed)
        
        # Loudness normalization
        loudness = self.meter.integrated_loudness(mixed)
        gain_db = self.TARGET_LOUDNESS_LUFS - loudness
        mixed *= 10 ** (gain_db / 20)
        
        # True peak limiting
        mixed = self._true_peak_limit(mixed, self.TRUE_PEAK_LIMIT_DB)
        
        # Export
        sf.write(output_path, mixed, self.SAMPLE_RATE, subtype='FLOAT')
        sf.write(output_path.replace('.wav', '.mp3'), mixed, self.SAMPLE_RATE)
        
        return MixResult(
            output_path=output_path,
            integrated_loudness_lufs=self.TARGET_LOUDNESS_LUFS,
            true_peak_db=self.TRUE_PEAK_LIMIT_DB,
            duration_sec=duration_sec
        )
    
    def _apply_ducking(self, mixed: np.ndarray, tracks: List[AudioTrack]) -> np.ndarray:
        """Sidechain ducking: Reduce music when voiceover is active"""
        # Find voiceover track
        vo_track = next((t for t in tracks if t.type == 'voiceover'), None)
        music_tracks = [t for t in tracks if t.type == 'music']
        
        if not vo_track or not music_tracks:
            return mixed
        
        # Load voiceover separately for envelope detection
        vo_audio, _ = sf.read(vo_track.path)
        if vo_audio.ndim > 1:
            vo_audio = vo_audio.mean(axis=1)
        
        # Envelope follower
        envelope = np.abs(vo_audio)
        envelope = np.convolve(envelope, np.ones(480)/480, mode='same')  # 10ms window
        
        # Ducking curve
        duck_amount = np.clip(envelope * 10, 0, 1)  # Scale factor
        duck_curve = 1 - duck_amount * 0.9  # Duck to -20dB (0.1)
        
        # Apply to music tracks in mixed signal
        # This is simplified - real implementation would process tracks separately
        return mixed
    
    def _master_bus(self, audio: np.ndarray) -> np.ndarray:
        """Gentle master bus compression"""
        # Soft knee compressor
        threshold = 0.5
        ratio = 2.0
        attack = 0.003
        release = 0.1
        
        # Simplified RMS compressor
        rms = np.sqrt(np.mean(audio**2, axis=1, keepdims=True))
        gain = np.where(rms > threshold, 
                       threshold + (rms - threshold) / ratio,
                       rms) / np.maximum(rms, 1e-10)
        
        # Smooth gain
        from scipy.signal import lfilter
        b = [attack]
        a = [1, -(1-attack)]
        gain_smooth = lfilter(b, a, gain.flatten()).reshape(-1, 1)
        
        return audio * gain_smooth
    
    def _true_peak_limit(self, audio: np.ndarray, limit_db: float) -> np.ndarray:
        """True peak limiter using oversampling"""
        limit_linear = 10 ** (limit_db / 20)
        peak = np.max(np.abs(audio))
        if peak > limit_linear:
            return audio * (limit_linear / peak)
        return audio
```

### 10.3 Video Color Grading

```python
# scripts/video/color_grade.py
"""
Color Grading Pipeline für Remotion Output
- LUT Application (Cine Log → Rec.709)
- Exposure/Contrast/Saturation
- Color Wheels (Lift/Gamma/Gain)
- Skin Tone Protection
- Vignette/Film Grain
"""

class ColorGrader:
    def __init__(self):
        self.luts = {
            "cine_log_to_rec709": "luts/cine_log_to_rec709.cube",
            "fuji_eterna": "luts/fuji_eterna.cube",
            "kodak_2383": "luts/kodak_2383.cube",
            "teal_orange": "luts/teal_orange.cube",
        }
    
    def grade_video(self, input_path: str, output_path: str, 
                    grade: ColorGrade) -> GradingResult:
        """
        FFmpeg filter complex:
        - lut3d for LUT
        - eq for brightness/contrast/saturation
        - colorbalance for lift/gamma/gain
        - curves for custom curves
        - vignette filter
        - noise for film grain
        """
        filters = []
        
        # LUT
        if grade.lut and grade.lut in self.luts:
            filters.append(f"lut3d={self.luts[grade.lut]}")
        
        # Basic correction
        if grade.exposure != 0 or grade.contrast != 1 or grade.saturation != 1:
            filters.append(f"eq=brightness={grade.exposure}:contrast={grade.contrast}:saturation={grade.saturation}")
        
        # Color wheels
        if any([grade.lift, grade.gamma, grade.gain]):
            # RGB colorbalance for each
            for channel, value in [('r', grade.lift[0]), ('g', grade.lift[1]), ('b', grade.lift[2])]:
                if value != 0:
                    filters.append(f"colorbalance=rs={value}:gs=0:bs=0")
            # ... gamma, gain similar
        
        # Vignette
        if grade.vignette > 0:
            filters.append(f"vignette=angle={grade.vignette * 3.14159}")
        
        # Film grain
        if grade.film_grain > 0:
            filters.append(f"noise=alls={grade.film_grain * 10}:allf=t+u")
        
        filter_str = ",".join(filters)
        
        cmd = [
            "ffmpeg", "-y",
            "-i", input_path,
            "-vf", filter_str,
            "-c:v", "libx264", "-preset", "slow", "-crf", "18",
            "-c:a", "copy",
            output_path
        ]
        
        subprocess.run(cmd, check=True)
        return GradingResult(output_path=output_path, filters_applied=filters)
```

---

## 11. Qualitätskontrolle & Gates

### 11.1 Quality Gate Engine

```python
# scripts/quality/gates.py
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Optional
import asyncio

class GateStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    SKIPPED = "skipped"

@dataclass
class QualityGate:
    name: str
    description: str
    metric: str
    threshold: float
    operator: str  # >=, <=, ==, !=
    severity: str  # error, warning, info
    auto_fix: Optional[str] = None  # Command to auto-fix

@dataclass
class GateResult:
    gate: QualityGate
    status: GateStatus
    value: float
    message: str
    fixed: bool = False

class QualityGateEngine:
    DEFAULT_GATES = [
        # Visual Quality
        QualityGate("clip_score", "CLIP Similarity to Reference", "clip_score", 0.82, ">=", "error"),
        QualityGate("vmaf", "VMAF Video Quality", "vmaf", 92, ">=", "error"),
        QualityGate("visual_artifacts", "Visual Artifact Detection", "artifact_score", 0.05, "<=", "warning"),
        
        # Audio Quality
        QualityGate("loudness", "Integrated Loudness (EBU R128)", "loudness_lufs", -14.0, "==", "error", 
                   "ffmpeg -i in -af loudnorm=I=-14:TP=-1:LRA=11 out"),
        QualityGate("true_peak", "True Peak Level", "true_peak_db", -1.0, "<=", "error",
                   "ffmpeg -i in -af limiter=limit=-1dB out"),
        QualityGate("lra", "Loudness Range", "lra", 11.0, "<=", "warning"),
        QualityGate("audio_sync", "Audio-Video Sync Drift", "sync_drift_ms", 40, "<=", "error"),
        
        # Caption Quality
        QualityGate("caption_overflow", "Caption Character Overflow", "max_caption_chars", 42, "<=", "error"),
        QualityGate("caption_confidence", "Caption Confidence (ASR)", "min_caption_confidence", 0.9, ">=", "warning"),
        QualityGate("caption_timing", "Caption Sync Accuracy", "caption_sync_ms", 100, "<=", "warning"),
        
        # Technical
        QualityGate("resolution", "Output Resolution", "resolution", "1080x1920", "==", "error"),
        QualityGate("framerate", "Output Framerate", "framerate", 30, "==", "error"),
        QualityGate("duration", "Output Duration", "duration_sec", 60.0, "==", "warning"),
        QualityGate("bitrate", "Video Bitrate", "bitrate_kbps", 8000, ">=", "warning"),
        QualityGate("codec", "Video Codec", "codec", "h264", "==", "error"),
        
        # Content Policy
        QualityGate("nsfw", "NSFW Content Detection", "nsfw_score", 0.1, "<=", "error"),
        QualityGate("pii", "PII Detection", "pii_score", 0.0, "==", "error"),
        QualityGate("copyright", "Copyright Detection", "copyright_score", 0.3, "<=", "warning"),
    ]
    
    def __init__(self, gates: List[QualityGate] = None):
        self.gates = gates or self.DEFAULT_GATES
        self.analyzers = {
            "clip_score": self._analyze_clip_score,
            "vmaf": self._analyze_vmaf,
            "loudness_lufs": self._analyze_loudness,
            "true_peak_db": self._analyze_true_peak,
            "sync_drift_ms": self._analyze_sync,
            "max_caption_chars": self._analyze_captions,
            "min_caption_confidence": self._analyze_caption_confidence,
            "resolution": self._analyze_technical,
            "framerate": self._analyze_technical,
            "duration_sec": self._analyze_technical,
            "bitrate_kbps": self._analyze_technical,
            "codec": self._analyze_technical,
            "nsfw_score": self._analyze_nsfw,
            "pii_score": self._analyze_pii,
            "copyright_score": self._analyze_copyright,
        }
    
    async def run_all(self, video_path: str, reference_path: str = None, 
                      captions_path: str = None) -> List[GateResult]:
        results = []
        for gate in self.gates:
            if gate.metric in self.analyzers:
                try:
                    value = await self.analyzers[gate.metric](video_path, reference_path, captions_path)
                    status = self._evaluate(gate, value)
                    results.append(GateResult(gate, status, value, 
                        f"{gate.name}: {value} (threshold: {gate.threshold} {gate.operator})"))
                except Exception as e:
                    results.append(GateResult(gate, GateStatus.FAILED, 0, f"Analysis failed: {e}"))
        return results
    
    def _evaluate(self, gate: QualityGate, value: float) -> GateStatus:
        ops = {
            ">=": lambda v, t: v >= t,
            "<=": lambda v, t: v <= t,
            "==": lambda v, t: abs(v - t) < 0.01 if isinstance(t, float) else v == t,
            "!=": lambda v, t: v != t,
        }
        passed = ops[gate.operator](value, gate.threshold)
        if passed:
            return GateStatus.PASSED
        return GateStatus.FAILED if gate.severity == "error" else GateStatus.WARNING
    
    async def _analyze_clip_score(self, video_path: str, ref_path: str, _) -> float:
        # Use CLIP to compare video frames to reference
        # Return average similarity score
        pass
    
    async def _analyze_vmaf(self, video_path: str, ref_path: str, _) -> float:
        # Run VMAF via ffmpeg libvmaf
        # Return VMAF score
        pass
    
    async def _analyze_loudness(self, video_path: str, _, __) -> float:
        # ffprobe -af loudnorm=print_format=json
        pass
    
    async def _analyze_true_peak(self, video_path: str, _, __) -> float:
        # ffprobe -af astats=metadata=1:reset=1
        pass
    
    async def _analyze_sync(self, video_path: str, _, captions_path: str) -> float:
        # Cross-correlation audio vs captions
        pass
    
    async def _analyze_captions(self, _, __, captions_path: str) -> float:
        # Check max characters per caption line
        pass
    
    async def _analyze_caption_confidence(self, _, __, captions_path: str) -> float:
        # Read confidence from caption JSON
        pass
    
    async def _analyze_technical(self, video_path: str, _, __) -> float:
        # ffprobe for resolution, fps, duration, bitrate, codec
        pass
    
    async def _analyze_nsfw(self, video_path: str, _, __) -> float:
        # NSFW classifier on keyframes
        pass
    
    async def _analyze_pii(self, video_path: str, _, __) -> float:
        # OCR + NER on frames
        pass
    
    async def _analyze_copyright(self, video_path: str, _, __) -> float:
        # Content ID matching
        pass
```

---

## 12. Persistenter Memory & Wissensgraph

### 12.1 SQLite + Vector + Graph Schema

```sql
-- scripts/memory/schema.sql

-- Projects & Videos
CREATE TABLE projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    prompt TEXT,
    style_dna_json TEXT,
    reference_video TEXT,
    status TEXT,  -- planning, producing, completed, failed
    created_at REAL,
    updated_at REAL,
    completed_at REAL,
    total_cost_usd REAL,
    total_duration_sec REAL
);

-- Agent Tasks (Execution History)
CREATE TABLE agent_tasks (
    id TEXT PRIMARY KEY,
    project_id TEXT REFERENCES projects(id),
    role TEXT,
    name TEXT,
    description TEXT,
    input_json TEXT,
    output_json TEXT,
    provider TEXT,
    model TEXT,
    tokens_used INTEGER,
    cost_usd REAL,
    status TEXT,  -- pending, running, completed, failed
    error TEXT,
    started_at REAL,
    completed_at REAL
);

-- Media Assets (Generated files)
CREATE TABLE media_assets (
    id TEXT PRIMARY KEY,
    project_id TEXT REFERENCES projects(id),
    task_id TEXT REFERENCES agent_tasks(id),
    type TEXT,  -- video, audio, image, caption, script, manifest
    file_path TEXT,
    metadata_json TEXT,
    hash_sha256 TEXT,
    size_bytes INTEGER,
    created_at REAL
);

-- Quality Reports
CREATE TABLE quality_reports (
    id TEXT PRIMARY KEY,
    project_id TEXT REFERENCES projects(id),
    video_path TEXT,
    gate_results_json TEXT,
    overall_status TEXT,  -- passed, failed, warning
    clip_score REAL,
    vmaf REAL,
    loudness_lufs REAL,
    true_peak_db REAL,
    created_at REAL
);

-- Provider Usage & Costs
CREATE TABLE provider_usage (
    id TEXT PRIMARY KEY,
    project_id TEXT REFERENCES projects(id),
    provider TEXT,
    model TEXT,
    capability TEXT,
    tokens_input INTEGER,
    tokens_output INTEGER,
    cost_usd REAL,
    latency_ms INTEGER,
    success BOOLEAN,
    timestamp REAL
);

-- Knowledge Graph: Entities
CREATE TABLE entities (
    id TEXT PRIMARY KEY,
    type TEXT,  -- repo, technology, person, concept, technique
    name TEXT UNIQUE,
    description TEXT,
    embedding BLOB,  -- Vector embedding (BLOB for sqlite-vec)
    properties_json TEXT,
    created_at REAL,
    updated_at REAL
);

-- Knowledge Graph: Relations
CREATE TABLE relations (
    id TEXT PRIMARY KEY,
    source_id TEXT REFERENCES entities(id),
    target_id TEXT REFERENCES entities(id),
    relation_type TEXT,  -- uses, depends_on, created_by, similar_to, part_of
    weight REAL DEFAULT 1.0,
    evidence_json TEXT,
    created_at REAL
);

-- Vector Index (using sqlite-vec extension)
-- CREATE VIRTUAL TABLE entity_vectors USING vec0(embedding FLOAT[384]);
```

### 12.2 Memory Manager

```python
# scripts/memory/manager.py
import sqlite3
import sqlite_vec
import numpy as np
from sentence_transformers import SentenceTransformer
from dataclasses import dataclass
from typing import List, Dict, Optional, Any
import json
import time

@dataclass
class Entity:
    id: str
    type: str
    name: str
    description: str
    embedding: np.ndarray
    properties: Dict

class MemoryManager:
    def __init__(self, db_path: str = "data/faceless_studio.db"):
        self.db_path = db_path
        self.encoder = SentenceTransformer('all-MiniLM-L6-v2')  # 384 dim
        self._init_db()
    
    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.execute("PRAGMA foreign_keys=ON")
        
        # Run schema
        with open("scripts/memory/schema.sql") as f:
            conn.executescript(f.read())
        
        # Create vector index
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS entity_vectors USING vec0(embedding FLOAT[384])")
        conn.commit()
        conn.close()
    
    def store_project(self, project: Project) -> str:
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT OR REPLACE INTO projects (id, name, prompt, style_dna_json, reference_video, 
                                             status, created_at, updated_at, total_cost_usd, total_duration_sec)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (project.id, project.name, project.prompt, json.dumps(project.style_dna),
              project.reference_video, project.status, project.created_at, time.time(),
              project.total_cost_usd, project.total_duration_sec))
        conn.commit()
        conn.close()
        return project.id
    
    def store_task(self, task: AgentTask):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO agent_tasks (id, project_id, role, name, description, input_json, 
                                     output_json, provider, model, tokens_used, cost_usd, 
                                     status, error, started_at, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (task.id, task.project_id, task.role.value, task.name, task.description,
              json.dumps(task.input_data), json.dumps(task.result) if task.result else None,
              task.assigned_provider, task.assigned_model, 
              task.result.get('usage', {}).get('total_tokens') if task.result else 0,
              task.cost, task.status, task.error, task.started_at, task.completed_at))
        conn.commit()
        conn.close()
    
    def add_entity(self, entity: Entity):
        conn = sqlite3.connect(self.db_path)
        emb_blob = entity.embedding.astype(np.float32).tobytes()
        conn.execute("""
            INSERT OR REPLACE INTO entities (id, type, name, description, embedding, properties_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (entity.id, entity.type, entity.name, entity.description, emb_blob,
              json.dumps(entity.properties), time.time(), time.time()))
        conn.execute("INSERT OR REPLACE INTO entity_vectors (rowid, embedding) VALUES (?, ?)",
                    (entity.id, emb_blob))
        conn.commit()
        conn.close()
    
    def search_entities(self, query: str, top_k: int = 10, entity_type: str = None) -> List[Entity]:
        query_emb = self.encoder.encode(query).astype(np.float32)
        conn = sqlite3.connect(self.db_path)
        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        
        sql = """
            SELECT e.id, e.type, e.name, e.description, e.properties_json, 
                   vec_distance_cosine(ev.embedding, ?) as distance
            FROM entities e
            JOIN entity_vectors ev ON e.id = ev.rowid
        """
        params = [query_emb.tobytes()]
        if entity_type:
            sql += " WHERE e.type = ?"
            params.append(entity_type)
        sql += " ORDER BY distance ASC LIMIT ?"
        params.append(top_k)
        
        rows = conn.execute(sql, params).fetchall()
        conn.close()
        
        return [Entity(
            id=r[0], type=r[1], name=r[2], description=r[3],
            properties=json.loads(r[4]),
            embedding=np.zeros(384)  # Not returned for efficiency
        ) for r in rows]
    
    def add_relation(self, source: str, target: str, relation_type: str, 
                     weight: float = 1.0, evidence: Dict = None):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO relations (id, source_id, target_id, relation_type, weight, evidence_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (f"{source}_{target}_{relation_type}", source, target, relation_type, weight,
              json.dumps(evidence) if evidence else None, time.time()))
        conn.commit()
        conn.close()
    
    def get_project_history(self, project_id: str) -> List[Dict]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        tasks = conn.execute("""
            SELECT * FROM agent_tasks WHERE project_id = ? ORDER BY started_at
        """, (project_id,)).fetchall()
        conn.close()
        return [dict(t) for t in tasks]
    
    def get_cost_breakdown(self, project_id: str) -> Dict:
        conn = sqlite3.connect(self.db_path)
        row = conn.execute("""
            SELECT provider, model, capability, SUM(cost_usd) as total_cost, COUNT(*) as calls
            FROM provider_usage WHERE project_id = ? GROUP BY provider, model, capability
        """, (project_id,)).fetchall()
        conn.close()
        return {f"{r[0]}/{r[1]}/{r[2]}": {"cost": r[3], "calls": r[4]} for r in row}
```

---

## 13. Windows Installer & Auto-Update

### 13.1 MSIX Packaging

```xml
<!-- packaging/msix/Package.appxmanifest -->
<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:desktop="http://schemas.microsoft.com/appx/manifest/desktop/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities">
  
  <Identity Name="FacelessStudioAI" 
            Publisher="CN=FacelessStudioAI" 
            Version="2.0.0.0" />
  
  <Properties>
    <DisplayName>Faceless Studio AI</DisplayName>
    <PublisherDisplayName>Faceless Studio AI</PublisherDisplayName>
    <Logo>Assets\StoreLogo.png</Logo>
    <Description>Autonomes hybrides Kino-Studio für KI-Video-Produktion</Description>
  </Properties>
  
  <Resources>
    <Resource Language="de-DE" />
    <Resource Language="en-US" />
  </Resources>
  
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Universal" MinVersion="10.0.19041.0" MaxVersionTested="10.0.26300.0" />
  </Dependencies>
  
  <Capabilities>
    <Capability Name="internetClient" />
    <Capability Name="internetClientServer" />
    <Capability Name="privateNetworkClientServer" />
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
  
  <Applications>
    <Application Id="FacelessStudioAI" Executable="FacelessStudioAI.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="Faceless Studio AI" 
                          Square150x150Logo="Assets\Square150x150Logo.png"
                          Square44x44Logo="Assets\Square44x44Logo.png"
                          Description="Autonomes hybrides Kino-Studio"
                          BackgroundColor="#1A1A2E">
        <uap:DefaultTile Wide310x150Logo="Assets\Wide310x150Logo.png" />
        <uap:SplashScreen Image="Assets\SplashScreen.png" />
      </uap:VisualElements>
      
      <Extensions>
        <desktop:Extension Category="windows.startupTask" Executable="FacelessStudioAI.exe" EntryPoint="Windows.FullTrustApplication">
          <desktop:StartupTask TaskId="FacelessStudioAI" Enabled="true" DisplayName="Faceless Studio AI" />
        </desktop:Extension>
        
        <uap:Extension Category="windows.fileTypeAssociation">
          <uap:FileTypeAssociation Name="faceless_project">
            <uap:SupportedFileTypes>
              <uap:FileType>.fsp</uap:FileType>
            </uap:SupportedFileTypes>
          </uap:FileTypeAssociation>
        </uap:Extension>
      </Extensions>
    </Application>
  </Applications>
</Package>
```

### 13.2 Tauri 2 Desktop Shell (Alternative)

```rust
// src-tauri/src/main.rs
use tauri::{Manager, State, AppHandle};
use tauri_plugin_updater::UpdaterExt;
use std::sync::Mutex;

struct AppState {
    python_process: Mutex<Option<std::process::Child>>,
    node_process: Mutex<Option<std::process::Child>>,
}

#[tauri::command]
async fn start_studio(state: State<'_, AppState>, app: AppHandle) -> Result<(), String> {
    // Start Python FastAPI backend
    let python = std::process::Command::new("python")
        .arg("-m")
        .arg("scripts.server")
        .spawn()
        .map_err(|e| e.to_string())?;
    *state.python_process.lock().unwrap() = Some(python);
    
    // Start Remotion Studio (dev) or serve static build (prod)
    #[cfg(debug_assertions)]
    let node = std::process::Command::new("pnpm")
        .arg("dev")
        .spawn()
        .map_err(|e| e.to_string())?;
    #[cfg(not(debug_assertions))]
    let node = std::process::Command::new("npx")
        .arg("remotion")
        .arg("studio")
        .arg("--port=3000")
        .spawn()
        .map_err(|e| e.to_string())?;
    *state.node_process.lock().unwrap() = Some(node);
    
    // Open Web Control Center
    tauri::async_runtime::spawn(async move {
        tokio::time::sleep(tokio::time::Duration::from_secs(3)).await;
        let _ = app.shell().open("http://localhost:8080", None);
    });
    
    Ok(())
}

#[tauri::command]
async fn check_updates(app: AppHandle) -> Result<Option<String>, String> {
    let updater = app.updater()?;
    let update = updater.check().await.map_err(|e| e.to_string())?;
    Ok(update.map(|u| u.version))
}

#[tauri::command]
async fn install_update(app: AppHandle) -> Result<(), String> {
    let updater = app.updater()?;
    let update = updater.check().await.map_err(|e| e.to_string())?;
    if let Some(update) = update {
        update.download_and_install().await.map_err(|e| e.to_string())?;
    }
    Ok(())
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_updater::Builder::new().build())
        .plugin(tauri_plugin_shell::init())
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_fs::init())
        .plugin(tauri_plugin_os::init())
        .manage(AppState {
            python_process: Mutex::new(None),
            node_process: Mutex::new(None),
        })
        .invoke_handler(tauri::generate_handler![start_studio, check_updates, install_update])
        .setup(|app| {
            // Check for updates on startup
            let handle = app.handle().clone();
            tauri::async_runtime::spawn(async move {
                tokio::time::sleep(tokio::time::Duration::from_secs(10)).await;
                let _ = check_updates(handle).await;
            });
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error running tauri application");
}
```

### 13.3 Auto-Update Server (GitHub Releases)

```yaml
# .github/workflows/release.yml
name: Release & Auto-Update

on:
  push:
    tags: ['v*']

jobs:
  build-msix:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20' }
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      
      - name: Build Tauri App
        run: |
          cd src-tauri
          cargo build --release
      
      - name: Build MSIX
        run: |
          # Use msix-packaging-tool or makeappx
          # Sign with certificate
      
      - name: Upload to GitHub Release
        uses: softprops/action-gh-release@v1
        with:
          files: |
            FacelessStudioAI_*.msix
            FacelessStudioAI_*_x64.msixbundle
          generate_release_notes: true
  
  update-manifest:
    runs-on: ubuntu-latest
    needs: build-msix
    steps:
      - name: Generate Update Manifest
        run: |
          # Create latest.yml for Tauri updater
          # Version, notes, pub_date, platform files with signatures
      
      - name: Deploy to GitHub Pages / CDN
        uses: peaceiris/actions-gh-pages@v3
        with:
          github_token: ${{ secrets.GITHUB_TOKEN }}
          publish_dir: ./update-manifest
```

---

## 14. Implementation Roadmap (Priorisiert)

### Phase 1: Foundation & Quality (M2A) — Woche 1-2
| Task | Beschreibung | Status |
|------|--------------|--------|
| 1.1 | Spec nach `docs/MILESTONE_2_HYBRID_CINEMA_STUDIO.md` speichern | 🔴 TODO |
| 1.2 | Priorisierten Roadmap & Task-Breakdown erstellen | 🔴 TODO |
| 1.3 | Repository Audit: Linting, Type-Check, Tests, CI Config | 🔴 TODO |
| 1.4 | Baseline-Video Quality verifizieren (FFprobe, CLIP, VMAF, Loudness) | 🔴 TODO |
| 1.5 | Echte Quality Gates implementieren (scripts/quality_gates.py) | 🔴 TODO |
| 1.6 | Reproduzierbare Test-Suite (Unit + Integration, getrennte Ordner) | 🔴 TODO |
| 1.7 | SQLite Schema + Migration System für Memory | 🔴 TODO |

### Phase 2: Provider Hub (M2B) — Woche 2-3
| Task | Beschreibung | Status |
|------|--------------|--------|
| 2.1 | Provider Registry Architecture (BaseProvider, ProviderRegistry) | 🔴 TODO |
| 2.2 | NVIDIA NIM Provider finalisieren (bereits vorhanden: nvidia_nim.py) | 🟡 Exists |
| 2.3 | Groq Provider implementieren | 🔴 TODO |
| 2.4 | Google Gemini Provider implementieren | 🔴 TODO |
| 2.5 | Local Provider: LM Studio, Ollama, llama.cpp | 🔴 TODO |
| 2.6 | Secure Credential Storage (Windows DPAPI / keyring) | 🔴 TODO |
| 2.7 | Provider Settings UI in Remotion Studio | 🔴 TODO |
| 2.8 | Semantic Router + Cost Tracking + Budget Manager | 🔴 TODO |
| 2.9 | Vertical Slice Test: NVIDIA NIM → Model Discovery → Test → Secure Store → Local Model → 2 Agent Tasks | 🔴 TODO |

### Phase 3: REA-Video Integration — Woche 3-4
| Task | Beschreibung | Status |
|------|--------------|--------|
| 3.1 | REA-Video Status prüfen (lokal in ./rea-video vorhanden) | 🔴 TODO |
| 3.2 | VIDEO.md Parser & Generator | 🔴 TODO |
| 3.3 | Style DNA Extractor (CLIP Embeddings, Color, Typography, Motion, Audio) | 🔴 TODO |
| 3.4 | Template Matching (Style DNA → Remotion Template) | 🔴 TODO |
| 3.5 | Template Preview Component (Side-by-Side Diff) | 🔴 TODO |
| 3.6 | Capsule Cinema Pipeline Integration | 🔴 TODO |

### Phase 4: Multi-Agent Engine — Woche 4-6
| Task | Beschreibung | Status |
|------|--------------|--------|
| 4.1 | Agent Framework (BaseAgent, Task, ProductionPlan) | 🔴 TODO |
| 4.2 | Planner Agent (Prompt → Task Graph) | 🔴 TODO |
| 4.3 | Researcher Agent (GitHub, Web, Papers) | 🔴 TODO |
| 4.4 | Writer Agent (Script, Captions, Metadata) | 🔴 TODO |
| 4.5 | Director Agent (Shot List, Style DNA Application) | 🔴 TODO |
| 4.6 | Editor Agent (Remotion Composition Generation) | 🔴 TODO |
| 4.7 | QA Agent (Quality Gates Auto-Run) | 🔴 TODO |
| 4.8 | Publisher Agent (Export, Upload, Thumbnails) | 🔴 TODO |
| 4.9 | Hardware-Aware Scheduler (GPU Affinität, VRAM Budget) | 🔴 TODO |

### Phase 5: Director Modes & UI — Woche 6-7
| Task | Beschreibung | Status |
|------|--------------|--------|
| 5.1 | Mode Enum & Session Management (Autonomous/Supervised/Collaborative/Manual) | 🔴 TODO |
| 5.2 | Supervised Mode Checkpoints UI | 🔴 TODO |
| 5.3 | Collaborative Mode (Yjs + WebRTC) | 🔴 TODO |
| 5.4 | Manual Mode (AI Assistant Panel) | 🔴 TODO |

### Phase 6: Media Generation — Woche 7-8
| Task | Beschreibung | Status |
|------|--------------|--------|
| 6.1 | Media Generator Registry | 🔴 TODO |
| 6.2 | TTS Generators (NVIDIA, ElevenLabs, Piper, Coqui) | 🔴 TODO |
| 6.3 | Music Generators (Suno, AudioLDM, MusicGen) | 🔴 TODO |
| 6.4 | SFX Generators | 🔴 TODO |
| 6.5 | Video Generators (NVIDIA Omni, ComfyUI) | 🔴 TODO |
| 6.6 | Image Generators (Flux, SDXL, DALL-E) | 🔴 TODO |
| 6.7 | Avatar Generators (SadTalker, Wav2Lip) | 🔴 TODO |
| 6.8 | Motion Capture (MediaPipe, RTMPose) | 🔴 TODO |

### Phase 7: Pixel Art Pipeline — Woche 8
| Task | Beschreibung | Status |
|------|--------------|--------|
| 7.1 | Aseprite Parser (.aseprite → JSON) | 🔴 TODO |
| 7.2 | Remotion Pixel Art Component Generator | 🔴 TODO |
| 7.3 | Palette Manager (Classic Palettes, Extraction, Quantization) | 🔴 TODO |
| 7.4 | Frame-Perfect Timing & Nearest-Neighbor Scaling | 🔴 TODO |

### Phase 8: Pro Audio/Video Editing — Woche 8-9
| Task | Beschreibung | Status |
|------|--------------|--------|
| 8.1 | Timeline Editor (Multi-Track, Razor, Keyframes) | 🔴 TODO |
| 8.2 | Audio Processor (EBU R128, Ducking, True Peak) | 🔴 TODO |
| 8.3 | Color Grading Pipeline (LUTs, Wheels, Vignette, Grain) | 🔴 TODO |

### Phase 9: Quality Gates & Policy — Woche 9
| Task | Beschreibung | Status |
|------|--------------|--------|
| 9.1 | Quality Gate Engine (CLIP, VMAF, Loudness, Sync, Captions) | 🔴 TODO |
| 9.2 | Auto-Fix für häufige Issues | 🔴 TODO |
| 9.3 | Policy Guardrails (NSFW, PII, Copyright) | 🔴 TODO |

### Phase 10: Memory & Knowledge Graph — Woche 9-10
| Task | Beschreibung | Status |
|------|--------------|--------|
| 10.1 | SQLite + sqlite-vec Setup | 🔴 TODO |
| 10.2 | Entity Extraction (Repos, Techs, Concepts) | 🔴 TODO |
| 10.3 | Relation Building (GraphRAG) | 🔴 TODO |
| 10.4 | Semantic Search & Context Injection | 🔴 TODO |

### Phase 11: Windows Installer — Woche 10-11
| Task | Beschreibung | Status |
|------|--------------|--------|
| 11.1 | Tauri 2 Setup + MSIX Packaging | 🔴 TODO |
| 11.2 | Code Signing (Zertifikat) | 🔴 TODO |
| 11.3 | Auto-Update (GitHub Releases + Tauri Updater) | 🔴 TODO |
| 11.4 | Startup Task, File Association, Uninstaller | 🔴 TODO |

### Phase 12: Integration & Polish — Woche 11-12
| Task | Beschreibung | Status |
|------|--------------|--------|
| 12.1 | End-to-End Integration Tests | 🔴 TODO |
| 12.2 | Performance Optimization (Render Time, Memory) | 🔴 TODO |
| 12.3 | Documentation (User Guide, API Docs, ADRs) | 🔴 TODO |
| 12.4 | Demo Videos & Marketing Assets | 🔴 TODO |

---

## 15. Sofortige Start-Reihenfolge (Nächste 4 Stunden)

1. **Spec speichern** → `docs/MILESTONE_2_HYBRID_CINEMA_STUDIO.md` ✅
2. **Roadmap & Tasks ableiten** → `TASKS.md` aktualisieren
3. **M2A beginnen**: Repository Audit (Lint, Type-Check, Tests)
4. **M2B beginnen**: Provider Settings UI + NVIDIA NIM Direct Connect
5. **REA-Video prüfen**: `./rea-video` Status & Integration testen
6. **Vertical Slice**: Provider Settings → NVIDIA Connect → Models → Test → Secure Store → Local Model → 2 Agent Tasks → Persist Results

---

## 16. Technische Constraints & Decisions

| Bereich | Decision | Rationale |
|---------|----------|-----------|
| **Video Engine** | Remotion 4.x + React 18 + TypeScript | Beste Developer Experience, Programmatisch steuerbar |
| **Backend** | Python 3.12 + FastAPI | ML Ecosystem, Async, Type Hints |
| **Local DB** | SQLite + sqlite-vec | Zero-Config, Embedded, Vector Support |
| **Vector Search** | sentence-transformers (all-MiniLM-L6-v2) | 384-dim, Fast, Good Quality |
| **Graph** | SQLite Relations + GraphRAG | Kein separater Graph DB nötig |
| **Secure Storage** | keyring (Windows Credential Manager) + Fernet Fallback | OS-native, Cross-Platform |
| **Local Models** | LM Studio / Ollama / llama.cpp / ComfyUI | De-facto Standards |
| **Scheduler** | Asyncio + Hardware Profiler | Lightweight, No External Deps |
| **Collaborative** | Yjs + WebRTC | CRDT, Real-time, Offline-capable |
| **Packaging** | Tauri 2 + MSIX | Native Windows, Small Bundle, Auto-Update |
| **CI/CD** | GitHub Actions | Native, Free for Public, Matrix Builds |

---

## 17. Erfolgs-Kriterien (Definition of Done)

| Kriterium | Zielwert |
|-----------|----------|
| **Video Quality** | CLIP ≥ 0.85, VMAF ≥ 95, Loudness -14±0.5 LUFS, True Peak ≤ -1 dBTP |
| **Render Time** | ≤ 3 Min für 60s 1080x1920 @ 30fps |
| **Cost per Video** | ≤ $0.50 (Cloud) / $0.00 (Local Only) |
| **Provider Latency** | P50 ≤ 2s (Text), ≤ 5s (TTS), ≤ 30s (Video) |
| **Local Model VRAM** | ≤ 8 GB für 7B Models, ≤ 16 GB für 13B |
| **Test Coverage** | ≥ 80% Unit, ≥ 60% Integration |
| **Memory Footprint** | ≤ 2 GB RAM (Idle), ≤ 8 GB (Producing) |
| **Startup Time** | ≤ 5s (Tauri App), ≤ 3s (Web UI) |
| **Auto-Update** | ≤ 30s Download + Install (Delta) |

---

## 18. Risiken & Mitigation

| Risiko | Wahrscheinlichkeit | Impact | Mitigation |
|--------|-------------------|--------|------------|
| NVIDIA NIM API Changes | Mittel | Hoch | Adapter Pattern, Version Pinning, Fallback Provider |
| REA-Video Integration Complex | Hoch | Mittel | Spike zuerst, Minimal Wrapper, Optional Feature |
| Local Model VRAM OOM | Hoch | Hoch | Dynamic Offloading, Quantization (GGUF), CPU Fallback |
| Collaborative Mode Sync Issues | Mittel | Mittel | Yjs CRDT, Conflict Resolution UI, Offline Queue |
| Windows Code Signing Cost | Niedrig | Hoch | Budget einplanen, EV Cert für SmartScreen |
| Quality Gate False Positives | Mittel | Mittel | Human-in-the-loop, Tunable Thresholds, Audit Log |
| Provider Cost Overrun | Niedrig | Hoch | Hard Budget Limits, Real-time Tracking, Alerts |

---

## 19. Appendix: File Structure (Target)

```
FacelessStudioAI/
├── docs/
│   ├── MILESTONE_2_HYBRID_CINEMA_STUDIO.md  ← THIS FILE
│   ├── ARCHITECTURE.md
│   └── ADR/
├── src/
│   ├── Root.tsx                      # Main Composition
│   ├── TemplatePreview.tsx           # Style DNA Preview
│   ├── studio/
│   │   ├── ProviderSettingsPanel.tsx
│   │   ├── CollaborativeDirector.tsx
│   │   ├── TimelineEditor.tsx
│   │   └── QualityDashboard.tsx
│   ├── pixel-art/
│   │   ├── PixelArtPipeline.ts
│   │   └── PaletteManager.ts
│   ├── editor/
│   │   ├── AudioProcessor.ts
│   │   └── ColorGrader.ts
│   └── basic-captions.element.tsx
├── scripts/
│   ├── providers/
│   │   ├── __init__.py               # BaseProvider, Registry
│   │   ├── nvidia_nim.py             # ✅ Exists
│   │   ├── groq.py
│   │   ├── gemini.py
│   │   ├── antigravity.py
│   │   ├── kilo.py
│   │   ├── mistral.py
│   │   ├── openrouter.py
│   │   ├── opencode_zen.py
│   │   ├── cloudflare.py
│   │   ├── huggingface.py
│   │   ├── omniroute.py
│   │   ├── lm_studio.py
│   │   ├── ollama.py
│   │   ├── llama_cpp.py
│   │   ├── comfyui.py
│   │   ├── router.py                 # Semantic Router
│   │   ├── budget.py                 # Budget Manager
│   │   └── credential_manager.py     # Secure Storage
│   ├── agents/
│   │   ├── __init__.py               # BaseAgent, Task, Plan
│   │   ├── planner.py
│   │   ├── researcher.py
│   │   ├── writer.py
│   │   ├── director.py
│   │   ├── editor.py
│   │   ├── qa.py
│   │   └── publisher.py
│   ├── scheduler/
│   │   ├── hardware_profiler.py
│   │   └── task_scheduler.py
│   ├── integrations/
│   │   ├── google_flow.py
│   │   ├── cap_capture.py
│   │   ├── rea_video_analyzer.py
│   │   └── rea_capsule.py
│   ├── media/
│   │   ├── generator.py              # Registry
│   │   ├── tts.py
│   │   ├── music.py
│   │   ├── sfx.py
│   │   ├── video.py
│   │   ├── image.py
│   │   ├── avatar.py
│   │   └── motion.py
│   ├── pixel_art/
│   │   ├── aseprite_parser.py
│   │   └── palette_manager.py
│   ├── audio/
│   │   └── processor.py
│   ├── video/
│   │   └── color_grade.py
│   ├── quality/
│   │   └── gates.py
│   ├── memory/
│   │   ├── manager.py
│   │   └── schema.sql
│   ├── capture_github.py             # ✅ Exists
│   ├── pipeline.py                   # ✅ Exists
│   ├── server.py                     # ✅ Exists
│   └── transcribe.py                 # ✅ Exists
├── src-tauri/                        # Tauri 2 Desktop App
│   ├── src/main.rs
│   ├── tauri.conf.json
│   └── Cargo.toml
├── packaging/
│   └── msix/
├── rea-video/                        # Local Copy (Submodule or Copy)
│   ├── scripts/
│   └── integrations/
├── data/
│   ├── faceless_studio.db            # SQLite
│   └── budget.db
├── public/
│   ├── captures/
│   ├── characters/
│   └── assets/
├── output/
├── tests/
│   ├── unit/
│   └── integration/
├── .github/workflows/
├── package.json
├── requirements.txt
├── Cargo.toml
├── Start-Studio.ps1
└── CLAUDE.md
```

---

**Ende der Spezifikation — Bereit für Implementation**