import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '@/lib/cn';

export type CardVariant = 'default' | 'elevated' | 'subtle';
export type CardPadding = 'none' | 'sm' | 'md' | 'lg';

export interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode;
  variant?: CardVariant;
  padding?: CardPadding;
  as?: 'div' | 'section' | 'article';
}

const VARIANT_CLASSES: Record<CardVariant, string> = {
  default:
    'bg-light-surface-container dark:bg-dark-surface-container border border-light-outline dark:border-dark-outline shadow-sm',
  elevated:
    'bg-light-surface-container dark:bg-dark-surface-container border border-light-outline dark:border-dark-outline shadow-md dark:shadow-sm',
  subtle:
    'bg-light-surface-hover/70 dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline',
};

const PADDING_CLASSES: Record<CardPadding, string> = {
  none: '',
  sm: 'p-sm',
  md: 'p-md',
  lg: 'p-lg',
};

export function Card({
  children,
  variant = 'default',
  padding = 'lg',
  as: Component = 'div',
  className,
  ...rest
}: CardProps) {
  return (
    <Component
      className={cn('rounded', VARIANT_CLASSES[variant], PADDING_CLASSES[padding], className)}
      {...rest}
    >
      {children}
    </Component>
  );
}
