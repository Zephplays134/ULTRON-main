# ⚡ ULTRON — Advanced Personal AI & Autonomous Intelligence System

### Beyond Voice Assistants. Beyond Automation. A New Level of Human–Computer Interaction.

**ULTRON** is an advanced, cross-platform personal AI assistant engineered to transform the way humans interact with computers. Combining real-time conversational intelligence, autonomous AI agents, visual perception, persistent memory, deep research, and system-level automation, ULTRON brings multiple dimensions of artificial intelligence together in one unified environment.

Designed around a modular architecture, ULTRON integrates powerful cloud-based AI models with locally hosted intelligence engines, allowing users to choose how their assistant thinks, listens, speaks, and operates.

Powered by Google's Gemini Live API and supporting multiple AI providers, ULTRON is designed to operate as more than a conventional chatbot. It can understand natural language, interact with the desktop, analyze visual information, process documents, conduct research, execute complex tasks, and maintain contextual awareness across sessions.

Its objective is simple:

**Create an intelligent digital system that doesn't just respond to commands, but actively helps users accomplish things.**

---

# 🚀 New in R4

The upgrades system, reworked from the ground up for a desktop assistant. One tool, `actions/upgrades.py`, runs the whole loop: earn coins for work actually finished (capped at 50 a call, reason on record), claim a once-a-day bonus, and spend them on three upgrades that each change something real:

| Upgrade | What it does | Cost per level |
|---|---|---|
| BRIEFING+ | Adds top news headlines to the briefing, one per level. | 60 / 120 / 180 |
| WAKE STAMINA | +60s awake window before auto-sleep, per level; kicks in on next start. | 40 / 80 / 120 |
| COIN ENGINE | +25% coins from every earn, per level; instant. | 50 / 100 / 150 |

XP ranks climb from Cadet to Legend, state lives in `data/upgrades.json`, WAKE STAMINA is read by main.py at startup, and BRIEFING+ is read live by the briefing tool. The shop shows every level, cost and effect up front — nothing hidden.

---

# 🚀 New in R3

Three add-ons land on top of the R2 revamp:

### Briefing Mode, the Seventh AI Mode

`actions/briefing.py` compiles one pass over what matters right now — weather (wttr.in, free and keyless), the machine's own status, and the routines schedule — and hands the block to the assistant, which narrates it in its own voice. `core/ai_modes.py` registers it as the seventh mode; the table below is seven rows now.

### The Update Center

The SETUP drawer has a `⬆ WHAT'S NEW` button. It opens a panel that reads `readme.md`, pulls out every "🚀 New in" section (this one, R2, MarkVII 100) newest first, and renders them in the app — version notes stop being something you learn about by visiting the repo.

### Incoming-Call Awareness

The `phone_calls` tool grows an `incoming` action: it opens voice.google.com's calls page, where ringing, missed calls and voicemail show. Honest about the limits: Google Voice has no ring API, so in google_voice mode the page is the listener, not the assistant — the tool never claims to have heard a ring. In twilio mode it reports that incoming ringing is not wired.

---

# 🚀 New in the R2 Revamp

R2 is the major revamp pass on top of MarkVII 100. Three things change:

### Clipboard Intelligence, as a Real Tool

The HUD panel that reacts to copied text was already there; now the assistant can reach the clipboard itself. `actions/clipboard.py` adds a `clipboard` tool with three verbs: `read` returns what the user last copied, and the assistant does the smart part in its own reply (summarize, translate, explain, correct); `copy` puts text on the clipboard exactly as given; `clear` empties it. The division of labor is deliberate: the tool is mechanical, the model is smart.

### The Safety Bypass Switch, in the Drawer

Safety Mark 58's user-controlled bypass used to live only in `config/api_keys.json`. It now has a `🛡 SAFETY BYPASS` row in the HUD's controls drawer, wired to the same state: flip it on and irreversible actions skip the confirmation gate (every one still written to `data/safety_audit.jsonl`, marked), flip it off and the gate asks again. The tool layer still has no path to `set_bypass()` — the switch belongs to the person in the chair, never the model. Turning it from the drawer also syncs `"safety_bypass"` back into `config/api_keys.json`, so a restart keeps where you left it.

### Version

`gui/theme.py` reads MARK VII 100 R2, and the HUD's protocol line shows R2.

---

# 🚀 New in MarkVII 100

### Seven AI Modes, Named in One Place

Every way to put ULTRON to work is now registered in `core/ai_modes.py`, so the HUD, this readme and any future settings page all quote the same names from the same place.

| Mode | What it does | Where it lives |
|---|---|---|
| Voice mode | The original live session: native audio in and out, screen and camera in context. | `core/gemini.py`, `providers/engine_pipeline.py` |
| Agent mode | Autonomous multi-step work on a time budget, announced by voice and interruptible. | `core/tasks/agents.py`, `agents/*.md` |
| Research mode | The quote-checking pipeline: plan, investigate, review, write, verify. | `core/tasks/research.py` |
| Local & third-party model mode | Whisper, Ollama, LM Studio, llama.cpp, vLLM, or any OpenAI-protocol API — nothing leaves the machine. | `providers/` |
| Multi-mode web search | Four search modes in one tool: news, research, price, compare. | `actions/web_search.py` |
| Coder mode | The built-in coding agent: builds, runs and fixes whole projects from one request. | `actions/dev_agent.py`, `actions/code_helper.py` |
| Briefing mode | One pass over what matters now — weather, machine status, routines due — compiled by the tool, narrated by the assistant. | `actions/briefing.py` |

### Safety Mark 58

A new layer on top of the confirmation gate (`core/safety_mark_58.py`):

- Every call is sorted into a risk tier — INFO (read-only), GUARDED (logged, undo stays available) or LOCKED (needs a human at the gate).
- A LOCKED call gets a wider confirmation window (240 s instead of 90 s); nothing is ever narrowed.
- Every verdict is appended to `data/safety_audit.jsonl`, one JSON line per call, so what was asked for and what was decided can be read back later.
- A user-controlled bypass switch exists: `"safety_bypass": true` in `config/api_keys.json` (or `save_safety_bypass(True)` in `memory/config_manager.py`) makes LOCKED calls run straight through, with every bypassed run still audited and marked. The switch is deliberately not exposed as a tool — the assistant can never toggle its own safety off.

### Phone Calls and Texts

ULTRON can now place calls and send text messages from its own line, (607) 319-2493, through the new `phone_calls` tool (`actions/phone_calls.py`).

- The provider comes from the `"phone"` section of `config/api_keys.json` and is **Google Voice by default**: a call opens the Google Voice dialer with the number already loaded, the Call button stays with the user, and once pressed the message is spoken in the assistant's own voice through the speakers, timed so the caller hears it through the microphone.
- Every call is gated: the first attempt answers with a question naming the number, and the call is only placed after the user says yes.
- Texts are typed into that number's thread and Enter pressed, reported as sent rather than confirmed.

### CI

A new workflow (`.github/workflows/ci.yml`) compiles the whole tree and runs pyflakes on every push, so a real bug fails the build before it can ship.

---

# 🧠 Core Intelligence

ULTRON combines several AI subsystems into a single conversational interface.

### Real-Time Conversational Intelligence
- Natural, low-latency voice conversations powered by Gemini Live.
- Real-time audio streaming and speech interaction.
- Context-aware responses that adapt to ongoing conversations.
- Multilingual communication with automatic language adaptation.
- Hybrid voice and keyboard interaction.
- Multiple selectable AI voices.
- ElevenLabs and alternative speech synthesis options.
- Local speech recognition and neural voice synthesis.
- Session continuity and extended conversations through context management.

### Multiple AI Engines & Model Providers

ULTRON is not restricted to a single AI provider.

Users can configure their preferred intelligence engine, including:

- Google Gemini Live.
- OpenAI-compatible APIs.
- Ollama.
- LM Studio.
- llama.cpp.
- vLLM.
- Groq.
- DeepSeek.
- Mistral.
- xAI.
- OpenRouter.
- Together AI.

The modular provider architecture allows users to configure speech recognition, language models, and speech synthesis independently.

This enables different configurations, from fully cloud-powered conversations to locally hosted AI pipelines.

### Persistent Memory & Contextual Awareness
- Remembers previous conversations and relevant personal context.
- Maintains project information and user preferences.
- Recalls information from earlier sessions.
- Session summaries and conversational continuity.
- Searchable long-term memory.
- Memory inspection and management through the interface.
- Context-aware responses based on stored information.

ULTRON is designed to maintain continuity rather than treating every conversation as an isolated interaction.

---

# 🤖 Autonomous Intelligence & Agent System

One of ULTRON's central capabilities is its ability to perform tasks beyond ordinary conversational responses.

### Autonomous Task Execution
- Breaks complex requests into multiple steps.
- Plans and executes supported actions.
- Uses available tools to accomplish objectives.
- Processes tool results and determines subsequent actions.
- Supports long-running background tasks.
- Allows users to monitor, redirect, or stop ongoing work.

### Background Agents
ULTRON can execute tasks independently of the active conversation.

Examples include:
- Conducting research for several minutes.
- Comparing products, technologies, and services.
- Investigating technical topics.
- Preparing structured reports.
- Processing information from multiple sources.
- Scheduling future research tasks.

Background tasks support checkpoints, allowing interrupted work to resume after application restarts.

### Deep Research Engine

ULTRON includes a structured research workflow:

1. **PLAN** — Identify research questions and objectives.
2. **INVESTIGATE** — Collect information from relevant sources.
3. **REVIEW** — Identify missing information and investigate further.
4. **WRITE** — Generate a structured report.
5. **VERIFY** — Check claims against collected source material.

Research reports can include citations, findings, confidence assessments, and supporting sources.

### Custom Agent Architecture
- Agents defined through Markdown configuration files.
- Individual agent instructions and tool permissions.
- Configurable execution budgets.
- Extensible agent architecture.
- Dedicated research and general-purpose agents.

---

# 🖥️ Advanced Desktop & System Automation

ULTRON integrates with the operating system to perform practical computer operations through natural-language commands.

### Desktop Control
- Launch desktop applications.
- Close applications by name.
- Manage application windows.
- Bring existing applications to the foreground.
- Execute keyboard shortcuts.
- Control mouse interactions.
- Type text and interact with desktop interfaces.
- Navigate and manage the desktop environment.

### System Management
- Adjust system volume.
- Control display brightness.
- Manage Wi-Fi settings.
- Execute system shortcuts.
- Access power-management operations.
- Monitor running applications.
- Perform supported shutdown and restart operations with user confirmation.

### Browser Automation
- Open websites and URLs.
- Navigate browser tabs.
- Interact with browser environments.
- Search and retrieve online information.
- Perform supported browser operations through natural language.

### File Intelligence
- Read and analyze local files.
- Summarize documents.
- Extract relevant information.
- Answer questions about document contents.
- Process information from supported file formats.

### Clipboard Intelligence
The `clipboard` tool (`actions/clipboard.py`, new in R2) makes the same intelligence available to the assistant itself: it reads what you copied, then summarizes, translates, explains or corrects it in its own reply.

ULTRON can recognize copied text and provide contextual operations such as:

- Translation.
- Summarization.
- Explanation.
- Text correction.

---

# 👁️ Visual Intelligence & Perception

ULTRON extends beyond audio-based interaction through visual input.

### Screen Awareness
- Capture and analyze screen content.
- Understand visible application interfaces.
- Interpret visual information.
- Answer questions about displayed content.
- Use screen context during conversations.

### Webcam Integration
- Access supported webcam input.
- Process visual information through compatible vision models.
- Combine visual input with conversational context.

### Dynamic Content Interface
ULTRON can display information directly inside its HUD, including:

- Web search results.
- News.
- Research findings.
- Video content.
- Images.
- Structured information.

---

# 🎙️ Advanced Voice Architecture

ULTRON's voice system is designed around configurable speech recognition, AI processing, and speech synthesis.

### Speech Recognition
- Gemini Live audio processing.
- Local Whisper-based speech recognition.
- Configurable transcription providers.
- Multilingual speech recognition.

### Speech Synthesis
- Gemini native voice generation.
- ElevenLabs integration.
- Piper neural voice synthesis.
- Operating-system voice support.
- Configurable speech providers.

### Voice Interaction Features
- Real-time conversational audio.
- Wake-word activation.
- Push-to-talk functionality.
- Audio device selection.
- Microphone testing and live input monitoring.
- Speaker selection and output volume control.
- Echo protection.
- Voice customization.
- Language-aware speech generation.
- Animated avatar lip synchronization.

---

# ⚙️ Intelligent HUD & User Interface

ULTRON features a dedicated graphical interface designed to bring its intelligence and system activity into one visual environment.

### Interactive HUD
- Futuristic command-center interface.
- Animated assistant avatar.
- Three-dimensional reactor core visualization.
- Real-time audio waveform.
- System performance gauges.
- CPU, RAM, and GPU monitoring.
- Temperature telemetry.
- Network activity visualization.
- Conversational transcript.
- Dynamic content display.
- Task and routine management panels.

### Animated Avatar
- Real-time lip synchronization.
- Facial animation.
- Eye movement and blinking.
- Contextual facial expressions.
- Visual listening and thinking states.
- Speaking and idle animations.

### Customization
- Assistant name customization.
- User name customization.
- Voice selection.
- Interface color customization.
- HUD appearance settings.
- Configurable interaction controls.

---

# 🛰️ Background Monitoring & Intelligent Routines

ULTRON includes a configurable routine engine that allows selected operations to happen automatically.

### Scheduled Routines
- One-time reminders.
- Weekly schedules.
- Monthly schedules.
- Repeating intervals.
- Startup-triggered instructions.
- Background tasks after periods of inactivity.

### Opening Briefing
ULTRON can provide a personalized briefing containing:
- Current time.
- Previous session context.
- News and relevant updates.
- Configurable briefing topics.

### Intelligent Check-ins
- Context-aware check-ins.
- Configurable inactivity intervals.
- Background news monitoring.
- Scheduled notifications.
- User-defined quiet hours.

### Smart Reminders
Supports operating-system scheduling integrations:
- Windows Task Scheduler.
- macOS LaunchAgents.
- Linux systemd.

---

# 🌐 Web Intelligence & Information Retrieval

ULTRON integrates web-based information retrieval into its conversational environment.

### Multi-Mode Search
- General web search.
- News discovery.
- Technical research.
- Product price searches.
- Product comparisons.
- Information retrieval.

### Research & Content Processing
- Reads retrieved web pages.
- Extracts relevant information.
- Uses supporting source material.
- Produces structured findings.
- Displays results in the dynamic content panel.

### Background Topic Monitoring
Users can configure topics to monitor for new developments and receive relevant updates.

---

# 📱 Remote Connectivity & Device Integration

ULTRON includes a remote dashboard that allows supported devices on the same local network to interact with the assistant.

Features include:
- QR-code-based device pairing.
- Mobile dashboard access.
- Remote assistant controls.
- Authenticated device sessions.
- Session expiration.
- Device revocation.
- Optional HTTPS configuration.
- Protected remote command handling.

---

# 🔌 Modular Plugin & Extension Architecture

ULTRON is designed to be extensible.

Its modular architecture allows developers to introduce additional capabilities without restructuring the entire application.

### Plugin System
- Add functionality through individual Python modules.
- Automatic plugin discovery.
- Extend the assistant's available skills.
- Integrate external services.
- Add custom tools and handlers.

### Modular Components
The architecture separates major subsystems, including:
- Core intelligence.
- AI providers.
- Speech engines.
- GUI and HUD.
- Actions and computer control.
- Plugins.
- Memory.
- Background agents.
- Configuration.
- Research and information retrieval.

---

# 🛡️ Security, Reliability & User Control

ULTRON incorporates several safeguards to improve reliability and protect user-controlled operations.

### Security Features
- Configurable API credentials.
- Protected configuration files.
- Remote dashboard authentication.
- Secure token handling.
- Optional encrypted dashboard communication.
- Separation of external content from trusted instructions.
- Restrictions on background-agent permissions.

### Execution Safety
- Confirmation requirements for sensitive system operations.
- Undo support for supported changes.
- Application process verification.
- Tool-result verification.
- Explicit reporting of failed or unverified actions.
- Protection against unintended application termination.

### Reliability
- AI model fallback mechanisms.
- Provider availability handling.
- Request timeouts.
- Background task checkpoints.
- Session continuity.
- Graceful handling of unsupported operating-system capabilities.

ULTRON aims to distinguish between an action that was requested, one that was executed, and one whose outcome was actually verified.

---

# 💻 Cross-Platform Architecture

ULTRON is designed to support:

- Windows.
- macOS.
- Linux.

Its modular system accommodates platform-specific integrations while maintaining a common conversational and intelligence architecture.

Some desktop automation, device access, and system-management capabilities depend on operating-system permissions and available integrations.

---

# 🔮 Development Philosophy

ULTRON is built around several principles:

1. **Modularity:** Every major subsystem should remain independently extensible.
2. **Autonomy:** AI should be capable of completing meaningful multi-step tasks.
3. **User Control:** Sensitive operations should remain under user control.
4. **Adaptability:** Users should be able to choose their AI providers and execution environment.
5. **Continuity:** Memory and context should extend beyond individual conversations.
6. **Transparency:** The assistant should communicate what it actually accomplished.
7. **Extensibility:** New capabilities should be integrable without rebuilding the entire system.

---

# 🚀 The Vision

ULTRON represents an ongoing effort to build a more capable form of personal artificial intelligence.

A system that can understand natural language, observe its environment, remember relevant information, investigate complex subjects, control supported applications, automate workflows, and operate through a unified intelligent interface.

The long-term vision extends beyond software: connecting artificial intelligence with physical hardware, embedded systems, robotics, and real-world automation.

---

### ⚡ ULTRON

*ProjectJarvisTech.*
