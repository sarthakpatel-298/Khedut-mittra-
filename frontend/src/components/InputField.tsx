import React from "react";

interface InputFieldProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  helperText?: string;
  error?: string | null;
}

export const InputField: React.FC<InputFieldProps> = ({
  label,
  helperText,
  error,
  className = "",
  id,
  ...props
}) => {
  const inputId = id || label.toLowerCase().replace(/[^a-z0-9]+/g, "-");
  return (
    <div className="w-full">
      <label htmlFor={inputId} className="label-text">
        {label}
      </label>
      <input
        id={inputId}
        {...props}
        className={`input-field ${error ? "border-red-500 focus:border-red-500 focus:ring-red-100" : ""} ${className}`}
      />
      {error ? (
        <p className="mt-1 text-xs font-medium text-red-600">{error}</p>
      ) : helperText ? (
        <p className="mt-1 text-xs text-slate-500">{helperText}</p>
      ) : null}
    </div>
  );
};

interface SelectFieldProps extends React.SelectHTMLAttributes<HTMLSelectElement> {
  label: string;
  helperText?: string;
  options: { value: string | number; label: string }[];
}

export const SelectField: React.FC<SelectFieldProps> = ({
  label,
  helperText,
  options,
  className = "",
  id,
  ...props
}) => {
  const selectId = id || label.toLowerCase().replace(/[^a-z0-9]+/g, "-");
  return (
    <div className="w-full">
      <label htmlFor={selectId} className="label-text">
        {label}
      </label>
      <select id={selectId} {...props} className={`input-field ${className}`}>
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
      {helperText && <p className="mt-1 text-xs text-slate-500">{helperText}</p>}
    </div>
  );
};

