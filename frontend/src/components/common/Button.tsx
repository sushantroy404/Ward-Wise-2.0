import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from '@/lib/cn';

export type ButtonVariant = 'primary' | 'secondary' | 'subtle' | 'ghost' | 'danger';
export type ButtonSize = 'sm' | 'md';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
  fullWidth?: boolean;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    'bg-light-primary text-light-on-primary hover:opacity-95 dark:bg-dark-primary dark:text-dark-on-primary',
  secondary:
    'bg-light-surface-hover text-light-on-surface border border-light-outline hover:bg-light-outline dark:bg-dark-surface-hover dark:text-dark-on-surface dark:border-dark-outline dark:hover:bg-dark-outline',
  subtle:
    'bg-light-primary-container text-light-on-primary-container hover:bg-light-outline dark:bg-dark-primary-container dark:text-dark-on-primary-container dark:hover:opacity-90',
  ghost:
    'bg-transparent text-light-on-surface-variant hover:bg-light-surface-hover hover:text-light-on-surface dark:text-dark-on-surface-variant dark:hover:bg-dark-surface-hover dark:hover:text-dark-on-surface',
  danger: 'bg-alert text-on-alert hover:opacity-95',
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: 'px-sm py-xs text-label-md',
  md: 'px-lg py-sm text-label-md',
};

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  leftIcon,
  rightIcon,
  fullWidth = false,
  className,
  type = 'button',
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      className={cn(
        'inline-flex items-center justify-center gap-xs rounded font-label transition-colors duration-state-change ease-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary dark:focus-visible:ring-dark-primary disabled:opacity-50 disabled:pointer-events-none',
        VARIANT_CLASSES[variant],
        SIZE_CLASSES[size],
        fullWidth && 'w-full',
        className,
      )}
      {...rest}
    >
      {leftIcon}
      {children}
      {rightIcon}
    </button>
  );
}
