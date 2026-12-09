export type ThemeMode = 'light' | 'dark';

export const SEMANTIC_COLORS = {
  alert: '#C8372D',
  onAlert: '#FFFEF9',
  online: '#3E9B6B',
  onOnline: '#181A17',
  amber: '#C99A2E',
  onAmber: '#181A17',
} as const;

export const LIGHT_TOKENS = {
  surface: '#FCFAF2',
  surfaceContainer: '#FFFEF9',
  surfaceHover: '#F5F2E6',
  outline: '#E6E2D3',
  onSurface: '#181A17',
  onSurfaceVariant: '#545750',
  primary: '#1E3D33',
  onPrimary: '#FFFEF9',
  primaryContainer: '#E8EFEA',
  onPrimaryContainer: '#1E3D33',
  backdropGradientStart: '#DDD7C7',
  backdropGradientEnd: '#BEB7A6',
  frostedSidebar: 'rgba(252, 250, 242, 0.72)',
  sidebarBlur: '20px',
} as const;

export const DARK_TOKENS = {
  surface: '#131310',
  surfaceContainer: '#1B1B17',
  surfaceHover: '#25251F',
  outline: '#2D2D26',
  onSurface: '#F2F0E8',
  onSurfaceVariant: '#A19F95',
  primary: '#6EE7B7',
  onPrimary: '#131310',
  primaryContainer: '#1E3D33',
  onPrimaryContainer: '#6EE7B7',
  frostedSidebar: 'rgba(27, 27, 23, 0.72)',
  sidebarBlur: '20px',
} as const;

export const SPACING_TOKENS = {
  xs: '4px',
  sm: '8px',
  md: '12px',
  lg: '16px',
  xl: '20px',
  '2xl': '24px',
} as const;

export const RADIUS_TOKENS = {
  sm: '4px',
  default: '8px',
  md: '8px',
  lg: '12px',
  full: '9999px',
} as const;

export const LAYOUT_DIMENSIONS = {
  topNavHeight: 56,
  leftSidebarWidth: '248px–264px',
  rightSidebarWidth: '312px–336px',
  maxContainerWidth: 1680,
} as const;

export const THEME_TOKENS = {
  name: 'Warm Paper & Evergreen',
  semantic: SEMANTIC_COLORS,
  light: LIGHT_TOKENS,
  dark: DARK_TOKENS,
  spacing: SPACING_TOKENS,
  radius: RADIUS_TOKENS,
  layout: LAYOUT_DIMENSIONS,
} as const;
