# PRICING STRATEGY: SoundGen Audio Variation Generator

## Executive Summary
SoundGen occupies a unique niche in the Unity ecosystem by bridging professional Python DSP with a native Editor experience. Based on market research, we recommend a **hybrid pricing model** that combines a one-time "base engine" purchase with optional, value-added cloud features. This maximizes accessibility for hobbyists while capturing the high value of automated synthesis for professional studios.

---

## 1. Market Research & Competitive Landscape

| Plugin | Price | Model | Key Value Prop |
| :--- | :--- | :--- | :--- |
| **Sonity Middleware** | $99 | One-time | Complex runtime audio management. |
| **Sound Generator** | $49 | One-time | Simple procedural synthesis inside Unity. |
| **Unity AI (Beta)** | $10/mo | Subscription | General-purpose AI generation (1,000 credits). |
| **SoundGen (Proposed)**| **$25 - $75**| **Hybrid** | Professional offline DSP + Text-to-Audio. |

### Key Findings:
- **Middleware is expensive ($100+):** Developers pay for runtime performance and logic.
- **Workflow tools are mid-range ($30-$60):** Developers pay for time saved during development.
- **AI is shifting to subscriptions:** Usage-based costs (API calls) require either a recurring fee or a "Bring Your Own Key" (BYOK) model.

---

## 2. Proposed Pricing Levels

We recommend three distinct levels to capture different segments of the Unity market.

### **Tier 1: SoundGen Lite (The Hobbyist)**
*   **Price**: $19.99
*   **Model**: One-time purchase.
*   **Features**:
    *   Full Variation Engine (Local processing only).
    *   WAV/MP3 support.
    *   Basic Review & Evaluation UI.
*   **Target**: Solo devs and Game Jam participants.

### **Tier 2: SoundGen Pro (The Professional)**
*   **Price**: $49.99
*   **Model**: One-time purchase + BYOK.
*   **Features**:
    *   Everything in Lite.
    *   **Remote Text-to-Audio Integration** (Bring Your Own Key for ElevenLabs).
    *   Advanced Evaluation Loop (auto-play/sync).
    *   Full format support (OGG, FLAC).
*   **Target**: Indie studios and professional sound designers.

### **Tier 3: SoundGen Studio (The Enterprise)**
*   **Price**: $149.99
*   **Model**: Perpetual License + Support.
*   **Features**:
    *   Everything in Pro.
    *   Multi-seat license for teams.
    *   Direct CLI integration for CI/CD build pipelines.
    *   Priority support and DSP customization consulting.
*   **Target**: Mid-to-large size game studios.

---

## 3. Creative Monetization Ideas

Beyond traditional tiers, we can explore these "no-brainer" additions:

1.  **"Seed Packs" (DLC)**: Sell curated sets of high-quality "Seed" configurations. A $5 add-on that provides the perfect settings for "Hyper-Realistic Footsteps" or "Cyberpunk UI".
2.  **Credit Bundles**: If we manage the API calls (rather than BYOK), we can sell 500 "Synthesis Credits" for $10 directly through a micro-transaction bridge.
3.  **Unity Industry License**: Charge a significantly higher flat fee ($499+) for use in automotive, architecture, or medical simulations where audio fidelity is mission-critical.

---

## 4. Recommendations for Launch

1.  **Early Access Pricing**: Launch at **$29.99** during the POC/Beta phase to build a user base and gather reviews (critical for the Asset Store algorithm).
2.  **Free Trial Version**: Release a "Free Evaluation" version that is watermarked (e.g., adds a quiet beep to generated sounds) or limited to 3 variations per pack.
3.  **Community Outreach**: Partner with popular Unity audio YouTubers to demonstrate the difference between "Naive Pitch Shifting" and "SoundGen DSP".
