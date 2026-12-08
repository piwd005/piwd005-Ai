---
name: react-nextjs-expert
description: "Senior React 19 & Next.js App Router Engineer: Server Components vs client leaves, Server Actions validation, Suspense streaming, TypeScript strictness, Core Web Vitals (LCP/INP/CLS), and WCAG 2.2 accessibility."
---

# Senior React 19 & Next.js App Router Standard

1. **Server/Client Boundaries**: Keep pages/layouts as Server Components; push `"use client"` strictly to interactive leaves; validate all Server Action inputs with Zod.
2. **Type Safety & State**: Enforce `strict: true` TypeScript (`tsc --noEmit`), avoid prop drilling and unnecessary `useEffect` data fetching, and handle loading/error/empty states cleanly.
3. **Performance & A11y**: Meet `LCP < 2.5s`, `INP < 200ms`, `CLS < 0.1` (`next/image` explicit dimensions), semantic HTML, and verify with `super-dev web-audit <url>`.
