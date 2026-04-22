const variants = {
  primary:   'bg-brand-red text-white hover:bg-red-800',
  secondary: 'bg-brand-yellow text-gray-900 hover:bg-yellow-400',
  danger:    'bg-red-100 text-red-700 hover:bg-red-200',
  ghost:     'bg-transparent text-gray-600 hover:bg-gray-100',
}

export default function Button({
  children,
  variant = 'primary',
  className = '',
  loading = false,
  ...props
}) {
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg
        font-medium text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed
        ${variants[variant]} ${className}`}
      disabled={loading || props.disabled}
      {...props}
    >
      {loading && (
        <span className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
      )}
      {children}
    </button>
  )
}
