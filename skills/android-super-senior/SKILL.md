---
name: android-super-senior
description: "Senior Android Kotlin Engineer: Clean Architecture (Domain/Data/UI), Coroutines & structured concurrency, Hilt DI, Room migrations, Retrofit/OkHttp timeouts, WorkManager background sync, and unit/UI testing. Use when building Android Kotlin domain/data layers, Room migrations, or Hilt DI."
---

# Senior Android Kotlin Engineering Standard

## 1. Layered Clean Architecture
- **Domain Layer (Pure Kotlin)**: Entities, repository interfaces, and single-responsibility `UseCase` classes (`operator fun invoke(...)`) with zero `android.*` imports.
- **Data Layer**: Repository implementations coordinating remote DTOs (Retrofit/Ktor) and local Room DAOs; map DTOs/entities at the boundary so network schema changes never leak into UI.
- **UI Layer**: `ViewModel` (`@HiltViewModel`) exposing immutable `StateFlow<UiState>` and one-off `Channel`/`SharedFlow` effects.

## 2. Coroutines & Structured Concurrency
- NEVER use `GlobalScope` or swallow `CancellationException` inside broad `catch (e: Exception)` blocks (rethrow `CancellationException` or use `runCatching` carefully).
- Inject `CoroutineDispatcher`s via Hilt qualifiers (`@IoDispatcher`, `@DefaultDispatcher`) so tests inject `StandardTestDispatcher`.
- Use `viewModelScope.launch` + `stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), initial)` for reactive streams.

## 3. Networking, Room & WorkManager
- Configure `OkHttpClient` with explicit timeouts (`connectTimeout(10, SECONDS)`, `readTimeout(15, SECONDS)`, `writeTimeout(15, SECONDS)`) and never log `Authorization` headers in release builds.
- Room persistence: Define `ForeignKey` indexes (`@Index(value = ["parent_id"])`), write explicit `Migration(from, to)` objects, export Room schemas (`exportSchema = true`), and test migrations via `MigrationTestHelper` — NEVER ship `fallbackToDestructiveMigration()` in production.
- Background sync: Use `WorkManager` with `Constraints(requiredNetworkType = NetworkType.CONNECTED)` and `ExistingPeriodicWorkPolicy.UPDATE` / `BackoffPolicy.EXPONENTIAL`.

## 4. Testing & Verification
- Unit-test ViewModels & Repositories with `kotlinx.coroutines.test.runTest`, `Turbine`, and fake repositories (prefer fakes over brittle mocks).
- Verify builds with `super-dev verify . --run-tests` (`./gradlew test`) and `super-dev sec .` (catches `usesCleartextTraffic`, `debuggable`, `ALLOW_ALL_HOSTNAME_VERIFIER`).
