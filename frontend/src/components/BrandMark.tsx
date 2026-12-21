/** Brand mark: a location pin carrying a medical cross, i.e. care plus guidance.
 *  `tile` draws it on a night-blue tile (app icon); `mono` uses currentColor only. */
export default function BrandMark({ size = 32, variant = "tile", className = "" }: {
  size?: number; variant?: "tile" | "mono"; className?: string;
}) {
  const pin = "M16 5.5c-4.6 0-8.25 3.5-8.25 7.95 0 5.2 6.35 11.15 7.5 12.2a1.1 1.1 0 0 0 1.5 0c1.15-1.05 7.5-7 7.5-12.2C24.25 9 20.6 5.5 16 5.5z";
  const cross = "M14.7 9.6h2.6v2.7H20v2.6h-2.7v2.7h-2.6v-2.7H12v-2.6h2.7z";
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden className={className}>
      {variant === "tile" ? (
        <>
          <rect width="32" height="32" rx="9" fill="#1F3BA3" />
          <path d={pin} fill="#fff" />
          <path d={cross} fill="#F2A93B" />
        </>
      ) : (
        <path d={pin + cross} fill="currentColor" fillRule="evenodd" />
      )}
    </svg>
  );
}
