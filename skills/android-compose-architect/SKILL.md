---
name: android-compose-architect
description: "Senior Android Jetpack Compose UI Architect: unidirectional data flow (UDF), StateFlow/collectAsStateWithLifecycle, Navigation Compose type-safe routes, Material 3 theming, recomposition stability, and adaptive layouts. Use when designing Jetpack Compose UIs, navigation, or adaptive Android layouts."
---

# Android Jetpack Compose Architecture Standard

## 1. Unidirectional Data Flow (UDF)
- Keep Composables stateless and previewable (`Screen(state: UiState, onEvent: (UiEvent) -> Unit)`), hoisting state out of leaf UI components.
- Expose a single immutable `StateFlow<UiState>` from `ViewModel` and collect it lifecycle-safely in UI with `collectAsStateWithLifecycle()`.
- Model screen states explicitly (`Loading`, `Empty`, `Content`, `Error(retryable)`), never fragmented boolean flags (`isLoading && isError`).

## 2. Recomposition Stability & Lazy Performance
- Annotate UI data classes containing collections with `@Immutable` or use `kotlinx.collections.immutable.ImmutableList` so the Compose compiler skips unchanged subtrees.
- Always provide stable `key = { it.id }` and `contentType = { ... }` in `LazyColumn` / `LazyVerticalGrid` items.
- Defer state reads inside animations/scrolls using lambda modifiers (`Modifier.offset { IntOffset(x(), 0) }`, `drawBehind`) and `derivedStateOf` for threshold checks (`showScrollToTop`).
- Never trigger side effects or ViewModel mutations directly during composition; use `LaunchedEffect(key)` or `DisposableEffect(key)`.

## 3. Navigation, Adaptive Layouts & Accessibility
- Use Navigation Compose type-safe `@Serializable` route objects; avoid passing complex Parcelables or raw JSON blobs in route strings (pass IDs and fetch in destination ViewModel).
- Support edge-to-edge rendering (`enableEdgeToEdge()`, `Scaffold` `innerPadding`, `WindowInsets.safeDrawing`) and `WindowWidthSizeClass` (`Compact`, `Medium`, `Expanded`) for phones, foldables, and tablets.
- Enforce `>= 48.dp` minimum touch targets, semantic `contentDescription` on interactive icons/images, and Material 3 color roles (`MaterialTheme.colorScheme.*`) for light/dark parity.
- Verify with `./gradlew testDebugUnitTest lint`.
