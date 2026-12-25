// Original illustrations drawn in SVG, so no image files or licences are needed.
export const Bowl = () => (
  <svg className="art" viewBox="0 0 400 230" role="img" aria-label="A steaming bowl of curry">
    <g stroke="#fff" strokeOpacity=".35" strokeWidth="6" fill="none" strokeLinecap="round">
      <path d="M150 70c-18-20 18-30 0-55M200 62c-18-20 18-30 0-55M250 70c-18-20 18-30 0-55" />
    </g>
    <ellipse cx="200" cy="112" rx="150" ry="34" fill="#ffe3b0" />
    <ellipse cx="200" cy="108" rx="132" ry="26" fill="#f08a1d" />
    {[[130,104,22,"#ffb13d"],[178,96,26,"#e4570f"],[232,102,24,"#ffc04d"],[272,108,18,"#d9480f"],[205,116,17,"#ffd166"],[152,116,14,"#c92a2a"]].map(([x,y,r,c]) => <circle key={x} cx={x} cy={y} r={r} fill={c} />)}
    <g fill="#40a02b"><path d="M188 92c10-20 30-18 34-10-10 14-24 16-34 10z" /><path d="M150 98c-14-14-32-8-34 0 12 10 26 8 34 0z" /><circle cx="248" cy="94" r="5" /><circle cx="216" cy="110" r="4" /></g>
    <path d="M50 112c6 70 70 108 150 108s144-38 150-108c-30 24-90 34-150 34S80 136 50 112z" fill="#2b1d4f" stroke="#7a5cc2" strokeWidth="3" />
    <path d="M92 164c60 26 156 26 216 0" stroke="#f08a1d" strokeWidth="6" fill="none" strokeLinecap="round" />
  </svg>
);

export const Scooter = () => (
  <svg className="art" viewBox="0 0 400 230" role="img" aria-label="A delivery rider on a scooter">
    <g fill="#fff" fillOpacity=".08"><path d="M20 210v-70h40v-30h40v100zM290 210V90h36v40h50v80z" /></g>
    <path d="M40 80c60-40 120 10 190-30s90-20 100-10" stroke="#fff" strokeOpacity=".4" strokeWidth="3" strokeDasharray="8 10" fill="none" />
    <path d="M338 12a22 22 0 0 0-22 22c0 16 22 36 22 36s22-20 22-36a22 22 0 0 0-22-22z" fill="#e4570f" /><circle cx="338" cy="34" r="8" fill="#fff" />
    <rect x="86" y="96" width="70" height="58" rx="8" fill="#ffb13d" /><path d="M86 116h70M121 96v20" stroke="#c96a0a" strokeWidth="4" />
    <path d="M150 156h62l26-52h22" stroke="#e4570f" strokeWidth="16" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    <path d="M110 176c6-36 60-30 76-6h60c10-24 20-40 40-44l22 50z" fill="#e4570f" />
    <path d="M176 96c14-20 42-14 44 8l26 8-6 14-36-8-10 34h-28z" fill="#5f3dc4" />
    <circle cx="208" cy="66" r="20" fill="#f4c29b" /><path d="M186 66a22 22 0 0 1 44-4h-24z" fill="#e4570f" />
    {[128, 290].map((x) => <g key={x}><circle cx={x} cy="184" r="28" fill="#1d1b20" /><circle cx={x} cy="184" r="12" fill="#cfc9dc" /></g>)}
    <path d="M40 214h320" stroke="#fff" strokeOpacity=".3" strokeWidth="4" strokeLinecap="round" />
  </svg>
);
