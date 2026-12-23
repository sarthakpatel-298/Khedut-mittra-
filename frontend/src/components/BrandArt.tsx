import React from "react";

export const KhedutMark: React.FC<{ className?: string }> = ({ className = "w-7 h-7" }) => (
  <svg viewBox="0 0 40 40" fill="none" className={className} aria-hidden="true">
    <rect width="40" height="40" rx="11" fill="currentColor" fillOpacity="0.16" />
    <path
      d="M20 31V18"
      stroke="currentColor"
      strokeWidth="2.5"
      strokeLinecap="round"
    />
    <path
      d="M20 22C20 15.5 14.5 11.5 9.5 11.5C9.5 17 13.5 22 20 22Z"
      fill="currentColor"
      fillOpacity="0.92"
    />
    <path
      d="M20 18.5C20 12.5 25 9 30.5 9C30.5 14.5 26.2 18.5 20 18.5Z"
      fill="#FCD34D"
    />
    <path
      d="M11 31C13.8 29.2 16.8 28.5 20 28.5C23.2 28.5 26.2 29.2 29 31"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeOpacity="0.7"
    />
  </svg>
);

export const FarmHeroArt: React.FC<{ className?: string }> = ({ className = "w-full h-auto" }) => (
  <svg
    viewBox="0 0 480 260"
    fill="none"
    className={className}
    role="img"
    aria-label="Stylized illustration of sunlit Saurashtra farmland"
  >
    <defs>
      <linearGradient id="kmSky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#144718" />
        <stop offset="100%" stopColor="#256B29" />
      </linearGradient>
      <linearGradient id="kmSun" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#FDE68A" />
        <stop offset="100%" stopColor="#F59E0B" />
      </linearGradient>
      <linearGradient id="kmHill1" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stopColor="#2E7D32" />
        <stop offset="100%" stopColor="#1B5E20" />
      </linearGradient>
      <linearGradient id="kmHill2" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#43A047" />
        <stop offset="100%" stopColor="#2E7D32" />
      </linearGradient>
    </defs>

    <rect width="480" height="260" rx="24" fill="url(#kmSky)" />
    {/* Soft Sun Glow */}
    <circle cx="378" cy="74" r="56" fill="#FDE68A" fillOpacity="0.12" />
    <circle cx="378" cy="74" r="32" fill="url(#kmSun)" />

    {/* Distant Hills */}
    <path
      d="M0 154C75 112 162 124 238 152C312 179 400 132 480 144V260H0V154Z"
      fill="url(#kmHill1)"
    />
    {/* Midground Field Slope */}
    <path
      d="M0 178C110 146 218 190 326 172C392 161 440 158 480 168V260H0V178Z"
      fill="url(#kmHill2)"
    />

    {/* Sunlit Crop Furrows */}
    <path d="M0 212C130 184 260 226 480 194V260H0V212Z" fill="#1B5E20" />
    <path d="M18 228C150 202 275 238 468 208" stroke="#A5D6A7" strokeOpacity="0.45" strokeWidth="2.5" strokeLinecap="round" />
    <path d="M0 244C145 220 290 250 480 226" stroke="#C8E6C9" strokeOpacity="0.32" strokeWidth="2.5" strokeLinecap="round" />

    {/* Stylized Sprouts */}
    <g transform="translate(88, 174)">
      <path d="M0 26V8" stroke="#ECFDF5" strokeWidth="2.5" strokeLinecap="round" />
      <path d="M0 16C0 9 -8 4 -15 4C-15 11 -9 16 0 16Z" fill="#BBF7D0" />
      <path d="M0 12C0 6 7 2 14 2C14 8 8 12 0 12Z" fill="#FDE68A" />
    </g>
    <g transform="translate(132, 186) scale(0.75)">
      <path d="M0 26V8" stroke="#ECFDF5" strokeWidth="2.5" strokeLinecap="round" />
      <path d="M0 16C0 9 -8 4 -15 4C-15 11 -9 16 0 16Z" fill="#DCFCE7" />
      <path d="M0 12C0 6 7 2 14 2C14 8 8 12 0 12Z" fill="#FCD34D" />
    </g>

    {/* Subtle Data Overlay Pill */}
    <rect x="28" y="28" width="166" height="58" rx="14" fill="#FFFFFF" fillOpacity="0.14" stroke="#FFFFFF" strokeOpacity="0.24" />
    <rect x="44" y="46" width="8" height="24" rx="4" fill="#BBF7D0" />
    <rect x="58" y="38" width="8" height="32" rx="4" fill="#FDE68A" />
    <rect x="72" y="52" width="8" height="18" rx="4" fill="#86EFAC" />
    <text x="94" y="52" fill="#ECFDF5" fontSize="11" fontWeight="700" fontFamily="Plus Jakarta Sans, sans-serif">
      Saurashtra Ready
    </text>
    <text x="94" y="68" fill="#BBF7D0" fontSize="10" fontFamily="Plus Jakarta Sans, sans-serif">
      EN · ગુજરાતી · हिंदी
    </text>
  </svg>
);

