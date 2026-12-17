---
name: react-nextjs-expert
description: "Senior React 19 & Next.js App Router Engineer: Server Components vs client leaves, Server Actions validation, Suspense streaming, TypeScript strictness, Core Web Vitals (LCP/INP/CLS), and WCAG 2.2 accessibility. Use when building React 19 / Next.js App Router components and Server Actions."
---

# Senior React 19 & Next.js App Router Standard

## 1. Server vs. Client Component Architecture
- Keep `page.tsx`, `layout.tsx`, and data-fetching containers as **React Server Components (RSC)** by default.
- Push `"use client"` strictly down to interactive leaf widgets (forms, modals, charts, client filters) to minimize JS bundle hydration cost.
- Never import server-only secrets, DB clients, or `process.env` secrets into `"use client"` modules; enforce `import "server-only"` on server data helpers.
- Validate 100% of **Server Actions** and Route Handlers (`app/api/**/route.ts`) with Zod schemas, check session + RBAC inside the Server Action (never assume the UI hid the button!), and call `revalidatePath`/`revalidateTag` explicitly.

## 2. TypeScript Strictness & State Hygiene
- Enforce `"strict": true`, `"noUncheckedIndexedAccess": true` in `tsconfig.json`, and verify with `npx tsc --noEmit`.
- Avoid `useEffect` for initial data fetching or derived state; compute derived values inline or via `useMemo` only when expensive, and use URL search params (`useSearchParams`) for shareable filter/pagination state.
- Wrap async RSC subtrees in `<Suspense fallback={<Skeleton />}>` and add `error.tsx` boundaries with recovery actions.

## 3. Core Web Vitals & WCAG 2.2 Accessibility
- **LCP (< 2.5s)**: Use `next/image` with explicit `width`/`height` (or `fill` + sized container) and `priority` on the above-the-fold hero image; preload critical fonts via `next/font`.
- **INP (< 200ms)**: Keep event handlers lean, defer non-urgent state updates with `useTransition`, and batch DOM measurements/mutations in `requestAnimationFrame()`.
- **CLS (< 0.1)**: Reserve dimensions on images, skeletons, and dynamic banners; never inject layout-shifting DOM above existing content.
- **Accessibility**: Semantic landmarks (`<main>`, `<nav>`, `<header>`), `<html lang>`, descriptive `<title>`, `alt` text on every image, accessible labels on icon buttons, and `>= 4.5:1` contrast.
- Verify live builds with `super-dev web-audit http://127.0.0.1:3000` (set `PIWD005_BROWSER_ALLOW_CDN=1` if external fonts/CDNs are required).
