import React, { forwardRef } from 'react';
import { cn } from '../../utils';

interface LabelProps extends React.LabelHTMLAttributes<HTMLLabelElement> {
  required?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export const Label = forwardRef<HTMLLabelElement, LabelProps>(
  ({ children, required = false, size = 'md', className, ...props }, ref) => {
    const sizeClasses = {
      sm: 'text-xs',
      md: 'text-sm',
      lg: 'text-base',
    };

    return (
      <label
        ref={ref}
        className={cn('block font-medium text-secondary-700 mb-1.5', sizeClasses[size], className)}
        {...props}
      >
        {children}
        {required && <span className="text-danger-500 ml-1" aria-hidden="true">*</span>}
      </label>
    );
  }
);

Label.displayName = 'Label';