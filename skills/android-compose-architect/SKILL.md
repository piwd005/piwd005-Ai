---
name: android-compose-architect
description: "Senior Android Jetpack Compose UI Architect: unidirectional data flow (UDF), StateFlow/collectAsStateWithLifecycle, Navigation Compose type-safe routes, Material 3 theming, recomposition stability, and adaptive layouts."
---

# Android Jetpack Compose Architecture Standard

1. **Unidirectional Data Flow (UDF)**: ViewModels expose immutable `UiState` via `StateFlow` and consume events through explicit intents; collect state with `collectAsStateWithLifecycle()`.
2. **Recomposition Performance**: Mark state models `@Immutable`/`@Stable`, pass stable keys to `LazyColumn`/`LazyVerticalGrid`, and hoist state out of leaf composables.
3. **Adaptive & Accessible UI**: Support window-size classes (`Compact`, `Medium`, `Expanded`), `48dp` minimum touch targets, `contentDescription` on icons/images, and edge-to-edge `WindowInsets`.
4. **Verification**: Run `./gradlew testDebugUnitTest lint` before completion.
