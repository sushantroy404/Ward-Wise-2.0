---
name: "Warm Paper & Evergreen"
description: "Nepal-centric community social network in a warm ivory paper and deep evergreen palette with a subtle beige-to-taupe atmospheric backdrop, frosted-glass navigation, and compact floating cards."
---

## Overview

Warm Paper & Evergreen anchors a Nepal-centric community social platform combining local discussions, civic engagement via Hello Sarkar, and contextual Gemini Insights. Light Mode pairs a subtle warm-beige-to-taupe atmospheric backdrop (`#DDD7C7` to `#BEB7A6`) with crisp off-white floating cards (`#FFFEF9`), sand-tinted hover/input surfaces (`#F5F2E6`), 1px warm-neutral borders (`#E6E2D3`), and deep evergreen (`#1E3D33`) accents. Dark Mode steps from `#131310` canvas to `#1B1B17` cards, `#25251F` inputs, and `#6EE7B7` interactive accents.

## Colors

The Light Mode palette is strictly enforced for all primary surfaces, text, borders, and semantic states. Evergreen (`#1E3D33`) anchors primary navigation active states, primary CTAs, and brand identity without overwhelming the feed. Semantic colors—alert red (`#C8372D`), online green (`#3E9B6B`), and muted amber (`#C99A2E`)—are reserved strictly for notification badges, active presence indicators, and reaction/status accents. Dark Mode tokens are defined for a future dark variant.

```yaml
colors:
  alert: "#C8372D"
  on-alert: "#FFFEF9"
  online: "#3E9B6B"
  on-online: "#181A17"
  amber: "#C99A2E"
  on-amber: "#181A17"
  light:
    surface: "#FCFAF2"
    surface-container: "#FFFEF9"
    surface-hover: "#F5F2E6"
    outline: "#E6E2D3"
    on-surface: "#181A17"
    on-surface-variant: "#545750"
    primary: "#1E3D33"
    on-primary: "#FFFEF9"
    primary-container: "#E8EFEA"
    on-primary-container: "#1E3D33"
  dark:
    surface: "#131310"
    surface-container: "#1B1B17"
    surface-hover: "#25251F"
    outline: "#2D2D26"
    on-surface: "#F2F0E8"
    on-surface-variant: "#A19F95"
    primary: "#6EE7B7"
    on-primary: "#131310"
    primary-container: "#1E3D33"
    on-primary-container: "#6EE7B7"
```

## Typography

Typography prioritizes crisp legibility and Facebook's compact information density. `Inter` is loaded via Google Fonts as the cross-platform equivalent to `Segoe UI`, `Helvetica`, and `Arial`. Body copy runs at `15px`, metadata and timestamps at `13px`, section headings at `17px` semibold, and page-level headings at `20px`.

```yaml
typography:
  title-lg:
    fontFamily: "Inter"
    fontSize: 20px
    fontWeight: 700
    lineHeight: 24px
    letterSpacing: -0.2px
  title-md:
    fontFamily: "Inter"
    fontSize: 17px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: -0.1px
  body-md:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 20px
  body-md-strong:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 600
    lineHeight: 20px
  label-md:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 600
    lineHeight: 16px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 16px
  label-xs:
    fontFamily: "Inter"
    fontSize: 11px
    fontWeight: 700
    lineHeight: 14px
```

## Layout & Spacing

The desktop shell uses a fixed `56px` top navigation bar and a balanced three-column composition: a narrow frosted-glass left navigation sidebar (`248px–264px`), a flexible central content column of independently stacked cards, and a right-hand utility column (`312px–336px`) where appropriate. At smaller viewports, columns collapse cleanly while keeping navigation and primary actions accessible. All spacing adheres to a strict `4px` grid with `12px–16px` (`gap-md` / `gap-lg`) gaps exposing the shared backdrop between floating cards.

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  xl: 20px
  2xl: 24px
```

## Elevation & Depth

Depth is achieved through independently floating `#FFFEF9` cards separated by clear gaps over a continuous warm-beige-to-taupe backdrop (`#DDD7C7` to `#BEB7A6`), reinforced by `1px` `#E6E2D3` borders and soft `shadow-sm` elevation. The persistent left navigation sidebar uses a restrained frosted-glass surface (`rgba(252, 250, 242, 0.72)` with `backdrop-filter: blur(20px)`) so the backdrop softly shows through while preserving high-contrast legibility.

## Shapes

Cards and media containers use `8px` (`rounded`) corner radii. Avatars, search inputs, and pill controls use `9999px` (`rounded-full`).

```yaml
rounded:
  sm: 4px
  DEFAULT: 8px
  md: 8px
  lg: 12px
  full: 9999px
```

## Motion & Micro-interaction

Interactions are immediate and utilitarian. Hover states on sidebar rows, action buttons, and icon circles transition background color in `100ms ease-out`. No decorative or looping animations are used.

```yaml
motion:
  state-change:
    duration: 100ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

Interface copy is direct, conversational, and authentic to a personal social feed: sentence case for prompts ("What's on your mind, Claire?"), concise timestamps ("2h", "45m", "Yesterday"), and clear verb labels ("Confirm", "Delete", "Add friend", "Like", "Comment", "Share").

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Avatar** → `@components/avatar.html` — `avatar-image`, `avatar-editable`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
