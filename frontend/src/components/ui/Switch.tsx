import React from 'react';
import { cn } from '../../utils';

interface SwitchProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  disabled?: boolean;
}

export const Switch = React.forwardRef<HTMLInputElement, SwitchProps>(
  ({ className, label, disabled, id, ...props }, ref) => {
    const switchId = id || `switch-${Math.random().toString(36).substr(2, 9)}`;

    return (
      <label className={cn('flex items-center gap-3 cursor-pointer', disabled && 'opacity-50 cursor-not-allowed')}>
        <span className="relative inline-flex h-6 w-11 items-center rounded-full transition-colors bg-secondary-300 peer-focus:ring-2 peer-focus:ring-primary-500/20 peer-focus:outline-none peer-checked:bg-primary-600" role="switch" aria-checked={props.checked}>
          <span className="inline-block h-4 w-4 transform rounded-full bg-white shadow ring-0 transition-transform peer-checked:translate-x-5" />
          <input
            type="checkbox"
            ref={ref}
            id={switchId}
            className="peer h-6 w-11 appearance-none bg-transparent rounded-full cursor-pointer"
            disabled={disabled}
            {...props}
          />
        </span>
        {label && <span className="text-sm font-medium text-secondary-700">{label}</span>}
      </label>
    );
  }
);

Switch.displayName = 'Switch';