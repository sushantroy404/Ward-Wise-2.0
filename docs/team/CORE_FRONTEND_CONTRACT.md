# Core Frontend Contract

> **Owner:** Person 1 (Core Frontend Developer)  
> **Branch:** `feature/frontend-home-profile`  
> **Design System:** Warm Paper & Evergreen (`design-reference/stitch_facebook_desktop_evergreen_theme/warm_paper_evergreen_design_system.md`)

This contract defines the shared frontend foundation, exported primitives, theme tokens, layout shell, and route integration rules for **Persons 2, 3, and 5**.

---

## 1. Stack & Path Alias

- **Runtime / Build:** React 19 + TypeScript (`strict: true`) + Vite 6 + Tailwind CSS 3 (`darkMode: 'class'`) + React Router DOM 7
- **Icons & Font:** `Inter` + `Material Symbols Outlined` (loaded in `frontend/index.html`)
- **Path Alias:** `@/*` maps to `frontend/src/*`

---

## 2. Theme & Design Tokens

### Theme Exports
- **Provider:** `ThemeProvider` from `@/app/ThemeProvider`
  - Props: `{ children: ReactNode; defaultTheme?: 'light' | 'dark' }`
  - Persists theme selection to `localStorage` (`wardwise-theme`) and toggles `.dark` on `document.documentElement`.
- **Hook:** `useTheme` from `@/hooks/useTheme`
  - Returns: `{ theme: ThemeMode; isDark: boolean; setTheme: (theme: ThemeMode) => void; toggleTheme: () => void }`
- **Token Constants:** `frontend/src/styles/tokens.ts`
  - Exports `THEME_TOKENS`, `LIGHT_TOKENS`, `DARK_TOKENS`, `SEMANTIC_COLORS`, `SPACING_TOKENS`, `RADIUS_TOKENS`, `LAYOUT_DIMENSIONS`, and `type ThemeMode`.
- **Global Styles & Utility Classes:** `frontend/src/styles/index.css`
  - `.atmospheric-canvas` (light warm-beige-to-taupe `#DDD7C7` → `#BEB7A6` and dark `#22231E` → `#131310` canvas)
  - `.frosted-sidebar` (light `rgba(252,250,242,0.72)` / dark `rgba(27,27,23,0.72)` with `backdrop-filter: blur(20px)`)
  - `.subtle-scrollbar`, `.material-symbols-outlined`, `.material-icon-filled`
- **Tailwind Theme Keys (`frontend/tailwind.config.js`):**
  - Light: `light-surface` (`#FCFAF2`), `light-surface-container` (`#FFFEF9`), `light-surface-hover` (`#F5F2E6`), `light-outline` (`#E6E2D3`), `light-on-surface` (`#181A17`), `light-on-surface-variant` (`#545750`), `light-primary` (`#1E3D33`), `light-on-primary` (`#FFFEF9`), `light-primary-container` (`#E8EFEA`), `light-on-primary-container` (`#1E3D33`)
  - Dark: `dark-surface` (`#131310`), `dark-surface-container` (`#1B1B17`), `dark-surface-hover` (`#25251F`), `dark-outline` (`#2D2D26`), `dark-on-surface` (`#F2F0E8`), `dark-on-surface-variant` (`#A19F95`), `dark-primary` (`#6EE7B7`), `dark-on-primary` (`#131310`), `dark-primary-container` (`#1E3D33`), `dark-on-primary-container` (`#6EE7B7`)
  - Semantic: `alert` (`#C8372D`), `on-alert`, `online` (`#3E9B6B`), `on-online`, `amber` (`#C99A2E`), `on-amber`
  - Spacing (`4px` grid): `xs` (`4px`), `sm` (`8px`), `md` (`12px`), `lg` (`16px`), `xl` (`20px`), `2xl` (`24px`)
  - Typography: `title-lg`, `title-md`, `body-md`, `body-md-strong`, `label-md`, `body-sm`, `label-xs`
  - Radii: `sm` (`4px`), `DEFAULT`/`md` (`8px`), `lg` (`12px`), `full` (`9999px`)

---

## 3. Shared Component Exports & Props

All shared primitives are exported from `@/components/common` (`frontend/src/components/common/index.ts`), and layout components from `@/components/layout` (`frontend/src/components/layout/index.ts`). Shared TypeScript interfaces live in `@/types/common`.

### `Card` (`@/components/common`)
- **Props (`CardProps`):**
  - `children: ReactNode`
  - `variant?: 'default' | 'elevated' | 'subtle'` (default `'default'`)
  - `padding?: 'none' | 'sm' | 'md' | 'lg'` (default `'lg'`)
  - `as?: 'div' | 'section' | 'article'` (default `'div'`)
  - Standard `HTMLAttributes<HTMLDivElement>`

### `Button` (`@/components/common`)
- **Props (`ButtonProps`):**
  - `variant?: 'primary' | 'secondary' | 'subtle' | 'ghost' | 'danger'` (default `'primary'`)
  - `size?: 'sm' | 'md'` (default `'md'`)
  - `leftIcon?: ReactNode`
  - `rightIcon?: ReactNode`
  - `fullWidth?: boolean`
  - Standard `ButtonHTMLAttributes<HTMLButtonElement>`

### `IconButton` (`@/components/common`)
- **Props (`IconButtonProps`):**
  - `'aria-label': string` (required)
  - `icon?: string` (Material Symbols icon name)
  - `children?: ReactNode`
  - `variant?: 'surface' | 'ghost' | 'primary'` (default `'surface'`)
  - `size?: 'sm' | 'md'` (default `'md'`)
  - `active?: boolean`

### `Input` (`@/components/common`)
- **Props (`InputProps`):**
  - `label?: string`
  - `hideLabel?: boolean`
  - `leftIcon?: string`
  - `rightElement?: ReactNode`
  - `shape?: 'pill' | 'rounded'` (default `'pill'`)
  - `inputSize?: 'sm' | 'md'` (default `'md'`)
  - `error?: string`
  - `containerClassName?: string`
  - Standard `InputHTMLAttributes<HTMLInputElement>`

### `UserAvatar` (`@/components/common`)
- **Export:** `import { UserAvatar, type UserAvatarProps, type AvatarSize } from '@/components/common';`
- **Props (`UserAvatarProps`):**
  - `name: string` (used for `alt` and automatic fallback initials if `src` is omitted or fails to load)
  - `src?: string`
  - `size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl'` (default `'md'`)
  - `shape?: 'circle' | 'rounded'` (default `'circle'`)
  - `online?: boolean` (renders `#3E9B6B` presence dot)
  - `badgeIcon?: string` (renders bottom-right circular icon badge)
  - `className?: string`
- **Usage:**
  ```tsx
  <UserAvatar name={user.name} src={user.avatarUrl} size="md" online={user.isOnline} />
  ```

### `PostCard` (`@/components/common`)
- **Export:** `import { PostCard, type PostCardProps } from '@/components/common';`
- **Data Type (`PostData` in `@/types/common`):**
  ```ts
  interface PostData {
    id: string;
    author: { id: string; name: string; avatarUrl?: string; profileTo?: string };
    community?: { id: string; name: string; to?: string };
    createdAtLabel: string;
    locationLabel?: string;
    visibility?: 'public' | 'community' | 'ward';
    content: string;
    media?: {
      type: 'image' | 'video';
      url: string;
      alt: string;
      variant?: 'full' | 'compact-left';
      categoryLabel?: string;
      headline?: string;
      summary?: string;
    };
    likeCount: number;
    commentCount: number;
    shareCount: number;
    isLiked?: boolean;
    isSaved?: boolean;
  }
  ```
- **Props (`PostCardProps`):**
  - `post: PostData` (required)
  - `currentUser?: UserSummary`
  - `onLike?: (post: PostData) => void`
  - `onCommentClick?: (post: PostData) => void`
  - `onCommentSubmit?: (post: PostData, commentText: string) => void`
  - `onShare?: (post: PostData) => void`
  - `onSave?: (post: PostData) => void`
  - `overflowActions?: PostOverflowAction[]` (`{ id, label, icon, tone?, onSelect }`)
  - `headerBadge?: ReactNode`
  - `extraActions?: ReactNode` (slot for feature-specific buttons such as Gemini summary or Hello Sarkar)
  - `commentsSection?: ReactNode` (optional expanded comments block rendered above the inline comment input)
  - `showCommentInput?: boolean` (default `true`; renders only when `onCommentSubmit` is provided)
- **Usage:**
  ```tsx
  <PostCard
    post={post}
    currentUser={currentUser}
    onLike={handleLike}
    onSave={handleSave}
    onShare={handleShare}
    onCommentSubmit={handleComment}
    overflowActions={[
      { id: 'report', label: 'Report Post', icon: 'flag', onSelect: handleReport },
    ]}
    extraActions={<GeminiTriggerButton post={post} />}
  />
  ```

---

## 4. Application Shell (`AppLayout`) & Navigation

- **Exports (`@/components/layout`):** `AppLayout`, `TopNavbar`, `LeftSidebar`, `LeftSidebarContent`, `RightSidebar`
- **Single Global Layout Rule:** All feature pages render inside the single `AppLayout` configured in `frontend/src/app/App.tsx` (or via a shared layout route). Do **not** create a second top navbar, left sidebar, or page shell inside any feature directory.
- **Dimensions & Responsive Behavior:**
  - `TopNavbar`: Fixed `56px` (`h-14`), search bar, centered nav tabs (`hidden md:flex`), theme toggle, optional create button, account avatar, and mobile drawer toggle (`lg:hidden`).
  - `LeftSidebar`: Sticky `248px` (`lg`) / `264px` (`xl`) frosted-glass sidebar on desktop (`hidden lg:flex`); accessible via slide-over drawer on mobile/tablet (`< lg`).
  - `RightSidebar`: `312px` (`md`) / `336px` (`xl`) sticky column (`hidden md:flex`), rendered only when `rightSidebar` is passed.
  - Mobile Bottom Bar: Renders the top 5 `topNavItems` on `< md` screens.
- **AppLayout Usage:**
  ```tsx
  <AppLayout
    topNavItems={TOP_NAV_ITEMS}
    sidebarNavItems={SIDEBAR_NAV_ITEMS}
    currentUser={currentUser}
    communities={communities}
    highlightLink={{ label: 'Gemini Insights', to: ROUTES.geminiInsights }}
    localPulse={localPulseItems}
    rightSidebar={<FeatureRightSidebar />}
  >
    {/* Page main column content */}
  </AppLayout>
  ```

---

## 5. Route Integration Conventions

Canonical route constants are defined in `frontend/src/app/routes.ts` (`ROUTES`):
- `/` — Home Feed (`ROUTES.home`)
- `/explore` — Explore (`ROUTES.explore`)
- `/following` — Following Feed (`ROUTES.following`)
- `/communities` — Communities Discovery (`ROUTES.communities`)
- `/communities/:slug` — Community Detail (`ROUTES.communityDetail`)
- `/notifications` — Notifications (`ROUTES.notifications`)
- `/profile` & `/profile/:id` — Profile (`ROUTES.profile`, `ROUTES.userProfile`)
- `/saved` — Saved Posts (`ROUTES.savedPosts`)
- `/events` — Events (`ROUTES.events`)
- `/gemini-insights` — Gemini Insights (`ROUTES.geminiInsights`)
- `/hello-sarkar` — Hello Sarkar Grievance (`ROUTES.helloSarkar`)
- `/admin` — Admin (`ROUTES.admin`)

**Integration rules for feature developers (Persons 2, 3, and 5):**
1. Build your page components inside your assigned `frontend/src/features/<feature-name>/` directory.
2. Export a clean top-level page component (and optional right-sidebar panel component if your design uses a right column) from `frontend/src/features/<feature-name>/index.ts`.
3. Coordinate with Person 1 to swap the corresponding `RoutePlaceholder` in `frontend/src/app/App.tsx` with your feature page component.
4. Keep page-specific components inside `features/<feature-name>/`; do not place feature-specific logic into `components/common/` or `components/layout/`.
5. Do not add Marketplace, private messaging, Stories, or mandatory location onboarding flows to the shared shell.

---

## 6. Files Other Developers Must Not Modify

To prevent merge conflicts and preserve a consistent shell across all branches, **Persons 2, 3, and 5 must NOT modify** the following files without coordinating with Person 1:
- `frontend/package.json` and `frontend/package-lock.json`
- `frontend/index.html`
- `frontend/tailwind.config.js`, `frontend/postcss.config.js`, `frontend/vite.config.ts`, `frontend/eslint.config.js`, `frontend/tsconfig*.json`
- `frontend/src/main.tsx` and `frontend/src/vite-env.d.ts`
- `frontend/src/app/ThemeProvider.tsx` and `frontend/src/app/theme-context.ts`
- `frontend/src/app/navigation.ts`
- `frontend/src/styles/tokens.ts` and `frontend/src/styles/index.css`
- `frontend/src/hooks/useTheme.ts`
- `frontend/src/lib/cn.ts`
- `frontend/src/types/common.ts`
- `frontend/src/components/common/*`
- `frontend/src/components/layout/*`
- `docs/team/CORE_FRONTEND_CONTRACT.md`

*(Note: `frontend/src/app/App.tsx` and `frontend/src/app/routes.ts` are owned by Person 1; feature route wiring should be coordinated through Person 1 or added cleanly at integration time.)*
