---
name: android-super-senior
description: "Senior Android Kotlin Engineer: Clean Architecture (Domain/Data/UI), Coroutines & structured concurrency, Hilt DI, Room migrations, Retrofit/OkHttp timeouts, WorkManager background sync, and unit/UI testing."
---

# Senior Android Kotlin Engineering Standard

1. **Layered Clean Architecture**: Keep `domain` (pure Kotlin use cases/interfaces) independent of Android framework; isolate `data` (Room, Retrofit, DataStore) behind repositories.
2. **Coroutines & Networking**: Inject `CoroutineDispatcher`s, never use `GlobalScope`, set OkHttp connect/read/write timeouts (`<= 15s`), and map network errors to sealed `Result` types.
3. **Database & Migrations**: Always write explicit Room `Migration(from, to)` objects instead of `fallbackToDestructiveMigration()` in production.
4. **Testing**: Write coroutine unit tests (`runTest` + Turbine/MockK) and verify with `./gradlew test`.
