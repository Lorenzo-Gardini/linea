import { useEffect, useId, useRef, type ReactNode } from 'react';

export interface Choice {
  value: string;
  label: string;
  danger?: boolean;
}

/**
 * A blocking question as a native modal <dialog> (Modern Web Guidance): the browser gives focus
 * containment, Esc and focus return. The first choice is the safe one and gets the focus;
 * `onClose('')` means dismissed without choosing.
 */
export function ChoiceDialog(props: {
  open: boolean;
  title: string;
  choices: Choice[];
  onClose: (value: string) => void;
  children?: ReactNode;
}) {
  const { open, title, choices, onClose, children } = props;
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      onClose={(e) => {
        const value = e.currentTarget.returnValue;
        e.currentTarget.returnValue = '';
        onClose(value);
      }}
    >
      <h1 id={id} className="dialog-title">
        {title}
      </h1>
      {children}
      <form method="dialog" className="actions">
        {choices.map((choice, i) => (
          <button
            key={choice.value}
            value={choice.value}
            autoFocus={i === 0}
            className={choice.danger ? 'danger-button' : undefined}
          >
            {choice.label}
          </button>
        ))}
      </form>
    </dialog>
  );
}
