import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from '@/lib/cn';

export type IconButtonVariant = 'surface' | 'ghost' | 'primary';
export type IconButtonSize = 'sm' | 'md';

export interface IconButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  'aria-label': string;
  children?: ReactNode;
  icon?: string;
  variant?: IconButtonVariant;
  size?: IconButtonSize;
  active?: boolean;
}

const VARIANT_CLASSES: Record<IconButtonVariant, string> = {
  surface:
    'bg-light-surface-hover text-light-on-surface hover:bg-light-outline dark:bg-dark-surface-hover dark:text-dark-on-surface dark:hover:bg-dark-outline',
  ghost:
    'bg-transparent text-light-on-surface-variant hover:bg-light-surface-hover hover:text-light-on-surface dark:text-dark-on-surface-variant dark:hover:bg-dark-surface-hover dark:hover:text-dark-on-surface',
  primary:
    'bg-light-primary-container text-light-on-primary-container hover:bg-light-outline dark:bg-dark-primary-container dark:text-dark-on-primary-container',
};

const SIZE_CLASSES: Record<IconButtonSize, string> = {
  sm: 'w-8 h-8 text-[18px]',
  md: 'w-9 h-9 text-[20px]',
};

export function IconButton({
  children,
  icon,
  variant = 'surface',
  size = 'md',
  active = false,
  className,
  type = 'button',
  ...rest
}: IconButtonProps) {
  return (
    <button
      type={type}
      className={cn(
        'inline-flex items-center justify-center rounded-full shrink-0 transition-colors duration-state-change ease-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary dark:focus-visible:ring-dark-primary disabled:opacity-50 disabled:pointer-events-none',
        VARIANT_CLASSES[variant],
        SIZE_CLASSES[size],
        active && 'text-light-primary dark:text-dark-primary',
        className,
      )}
      {...rest}
    >
      {icon ? (
        <span
          aria-hidden="true"
          className={cn('material-symbols-outlined', active && 'material-icon-filled')}
        >
          {icon}
        </span>
      ) : (
        children
      )}
    </button>
  );
}
