# Demo: Spaceship Lander (Audio Plugin Evaluation)

This is a minimal 2D physics-based Unity project used to evaluate the **Audio Variation Generator** plugin.

## Setup Instructions

1.  **Open Project**: Open this folder (`audio-variation-generator/demo-spaceship-lander`) in Unity 2021.3+.
2.  **Import Plugin**: Follow the instructions in the [Plugin README](../unity-plugin/com.variations.generator/README.md) to add the generator package to this project.
3.  **Generate Audio**:
    - Open **Window > Audio > Variation Generator**.
    - Generate a "Thruster" pack using a short engine loop.
    - Generate an "Impact" pack using a metal crash or thump sound.
4.  **Sync Packs**:
    - Right-click the generated folders and use **Create > Audio > Sync Variation Pack from Folder**.
5.  **Scene Setup**:
    - Create a new 2D Scene.
    - **Spaceship**: Create a Sprite with a `Rigidbody2D`, `PolygonCollider2D`, and the `SpaceshipController`, `SpaceshipAudio` scripts.
    - **Landing Pad**: Create a Sprite with a `BoxCollider2D` and the `LandingPad` script. Tag the Player appropriately.
    - **Audio Sources**: Add two `AudioSource` components to the spaceship and link them to the `SpaceshipAudio` fields.
    - **Assign Packs**: Drag your synced `VariationPack` assets into the `Thrust Pack` and `Impact Pack` fields on the spaceship.

## Evaluation Goals
- Verify that the thruster sound feels "dynamic" and less repetitive during flight.
- Confirm that landing/crashes use different variations each time.
