import React, { useState } from 'react';
import { ChevronDown } from 'lucide-react';
import { cn } from '../../utils';

interface AccordionProps {
  children: React.ReactNode;
  type?: 'single' | 'multiple';
  collapsible?: boolean;
  className?: string;
  value?: string | string[];
  onValueChange?: (value: string | string[]) => void;
}

export function Accordion({ children, type = 'single', collapsible = true, className, value, onValueChange }: AccordionProps) {
  const [openValues, setOpenValues] = useState<string[]>(
    value ? (Array.isArray(value) ? value : [value]) : []
  );

  const handleToggle = (itemValue: string) => {
    if (type === 'single') {
      const newValue = openValues.includes(itemValue) && collapsible ? [] : [itemValue];
      setOpenValues(newValue);
      onValueChange?.(newValue[0] || '');
    } else {
      const newValue = openValues.includes(itemValue)
        ? openValues.filter(v => v !== itemValue)
        : [...openValues, itemValue];
      setOpenValues(newValue);
      onValueChange?.(newValue);
    }
  };

  const isOpen = (itemValue: string) => openValues.includes(itemValue);

  return (
    <div className={cn('space-y-2', className)}>
      {React.Children.map(children, (child) => {
        if (!React.isValidElement(child)) return child;
        return React.cloneElement(child as React.ReactElement<any>, {
          isOpen: isOpen((child as React.ReactElement<any>).props.value),
          onToggle: () => handleToggle((child as React.ReactElement<any>).props.value),
        });
      })}
    </div>
  );
}

interface AccordionItemProps {
  children: React.ReactNode;
  value: string;
  className?: string;
  isOpen?: boolean;
  onToggle?: () => void;
}

export function AccordionItem({ children, value, className, isOpen, onToggle }: AccordionItemProps) {
  return (
    <div className={cn('border border-secondary-200 rounded-xl overflow-hidden', className)}>
      {React.Children.map(children, (child) => {
        if (!React.isValidElement(child)) return child;
        return React.cloneElement(child as React.ReactElement<any>, {
          isOpen,
          onToggle,
        });
      })}
    </div>
  );
}

interface AccordionTriggerProps {
  children: React.ReactNode;
  className?: string;
  isOpen?: boolean;
  onToggle?: () => void;
}

export function AccordionTrigger({ children, className, isOpen, onToggle }: AccordionTriggerProps) {
  return (
    <button
      type="button"
      onClick={onToggle}
      className={cn(
        'w-full px-6 py-4 text-left font-medium text-secondary-900 transition-colors',
        'hover:bg-secondary-50 focus:outline-none focus:ring-2 focus:ring-primary-500 focus:ring-inset',
        className
      )}
      aria-expanded={isOpen}
    >
      <div className="flex items-center justify-between">
        <span>{children}</span>
        <ChevronDown
          className={cn(
            'w-5 h-5 text-secondary-400 transition-transform flex-shrink-0',
            isOpen && 'rotate-180'
          )}
          aria-hidden="true"
        />
      </div>
    </button>
  );
}

interface AccordionContentProps {
  children: React.ReactNode;
  className?: string;
  isOpen?: boolean;
}

export function AccordionContent({ children, className, isOpen }: AccordionContentProps) {
  if (!isOpen) return null;

  return (
    <div className={cn('overflow-hidden', className)}>
      <div className="px-6 pb-4 animate-accordion-down">
        {children}
      </div>
    </div>
  );
}