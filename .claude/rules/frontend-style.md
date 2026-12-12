---
paths:
  - "web/src/**"
---

# Frontend style

- **Colours are theme tokens** defined once in `web/src/index.css` (`@theme`). No literal hex or
  Tailwind palette colours in components, except colours that come from the strip itself (preview
  pixels, palette swatches, a picked colour).
- **Server state is React Query,** reading through the generated client in `web/src/api/`. No
  `fetch` calls in components and no hand-written response types.
- **Controls come from the effect's JSON schema.** The settings form renders a field per
  property of `params_schema`; don't special-case an effect in the UI.
- Size with the Tailwind scale. No nested ternaries; use early returns or a small component.
- Don't persist UI state (localStorage, cookies) unless asked; the server holds what matters.
- Every screen has its loading, empty and error states, and works on a phone first: the remote is
  mostly used from one.
- Check the screen in a browser against the simulator (phone width and desktop) before calling
  it done.
