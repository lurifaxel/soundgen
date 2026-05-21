# Noise Cancelling App

Goal: Create an app that can reduce the noise around it.

## POC instructions

Bygg en minimal MacBook-app/CLI som testar fysisk aktiv brusreducering i en enda lokal punkt. Första målet är inte AI, mobilapp eller snygg UI, utan att bevisa att vi kan mäta latency, spela in/spela upp med låg fördröjning och få mätbar dB-reduktion vid en mikrofon. Börja med MacBookens inbyggda mic/högtalare om det går, men stöd extern USB-mic och trådad högtalare eftersom det sannolikt krävs för bra resultat.

Första implementationen: lista audio devices, mät round-trip latency, spela upp en testton 80–300 Hz, spela in mikrofonen, och implementera enkel tonkansellering med justerbar fas/amplitud. När det fungerar: mät sekundärvägen högtalare → mikrofon och implementera enkel FxLMS/FxNLMS-loop. Varje körning ska spara config, latency, före/efter-WAV och en enkel dB-rapport.

Definition of done för POC v1: appen kan reproducibelt visa minst några dB reduktion för en stabil låg frekvens i fast geometri, med före/efter-spektrum och tydlig latencyrapport. Lägg inte tid på Bluetooth, ML-modeller, moln, login, React-UI eller bredbandsbrus förrän smalbandskanselleringen fungerar stabilt.