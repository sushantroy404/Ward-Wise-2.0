import { forwardRef, type InputHTMLAttributes, type ReactNode } from 'react';
import { cn } from '@/lib/cn';

export type InputShape = 'pill' | 'rounded';
export type InputSize = 'sm' | 'md';

export interface InputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'size'> {
  label?: string;
  hideLabel?: boolean;
  leftIcon?: string;
  rightElement?: ReactNode;
  shape?: InputShape;
  inputSize?: InputSize;
  error?: string;
  containerClassName?: string;
}

const SIZE_CLASSES: Record<InputSize, string> = {
  sm: 'h-8 text-body-sm',
  md: 'h-9 text-body-sm',
};

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  {
    label,
    hideLabel = false,
    leftIcon,
    rightElement,
    shape = 'pill',
    inputSize = 'md',
    error,
    containerClassName,
    className,
    id,
    ...rest
  },
  ref,
) {
  return (
    <div className={cn('flex flex-col gap-xs', containerClassName)}>
      {label ? (
        <label
          htmlFor={id}
          className={cn(
            hideLabel
              ? 'sr-only'
              : 'font-label text-label-md text-light-on-surface dark:text-dark-on-surface',
          )}
        >
          {label}
        </label>
      ) : null}
      <div className="relative flex items-center w-full">
        {leftIcon ? (
          <span
            aria-hidden="true"
            className="material-symbols-outlined text-[18px] text-light-on-surface-variant dark:text-dark-on-surface-variant absolute left-md pointer-events-none"
          >
            {leftIcon}
          </span>
        ) : null}
        <input
          ref={ref}
          id={id}
          aria-invalid={error ? 'true' : undefined}
          className={cn(
            'w-full bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline font-body text-light-on-surface dark:text-dark-on-surface placeholder:text-light-on-surface-variant dark:placeholder:text-dark-on-surface-variant focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary transition-colors duration-state-change',
            shape === 'pill' ? 'rounded-full' : 'rounded',
            SIZE_CLASSES[inputSize],
            leftIcon ? 'pl-10' : 'pl-md',
            rightElement ? 'pr-10' : 'pr-md',
            error && 'border-alert focus:ring-alert',
            className,
          )}
          {...rest}
        />
        {rightElement ? <div className="absolute right-sm flex items-center">{rightElement}</div> : null}
      </div>
      {error ? <p className="font-body text-body-sm text-alert">{error}</p> : null}
    </div>
  );
});
