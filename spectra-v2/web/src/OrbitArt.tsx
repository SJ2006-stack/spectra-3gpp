import { useId } from 'react';

/** A schematic of the satellite downlink, independent of the recorded data. */
export default function OrbitArt() {
  const id = 'orbit' + useId().replace(/[^\w-]/g, '');
  const paint = (name: string) => 'url(#' + id + name + ')';
  const series = (count: number) => Array.from({ length: count }, (_, i) => i);
  return (
    <svg viewBox="0 0 600 410" width="100%" style={{ display: 'block' }} aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id={id+'space'}>
          <stop stopColor="#17447c"/><stop offset="1" stopColor="#081b35"/>
        </radialGradient>
        <radialGradient id={id+'earth'}>
          <stop offset=".74" stopColor="#071a36"/><stop offset=".925" stopColor="#0d3966"/>
          <stop offset=".982" stopColor="#1661a8"/><stop offset=".997" stopColor="#369ce7"/>
          <stop offset="1" stopColor="#bcf0ff"/>
        </radialGradient>
        <radialGradient id={id+'air'}>
          <stop offset=".83" stopColor="#3485f4"/><stop offset=".87" stopColor="#3485f4" stopOpacity=".36"/>
          <stop offset="1" stopColor="#3485f4" stopOpacity="0"/>
        </radialGradient>
        <radialGradient id={id+'spot'}>
          <stop stopColor="#62ffd7" stopOpacity=".88"/><stop offset="1" stopColor="#33efc4" stopOpacity="0"/>
        </radialGradient>
        <linearGradient id={id+'metal'} x2=".8" y2="1">
          <stop stopColor="#fff"/><stop offset=".32" stopColor="#dce9f9"/><stop offset=".48" stopColor="#93b4d8"/>
          <stop offset=".58" stopColor="#d5e8ff"/><stop offset="1" stopColor="#4f739e"/>
        </linearGradient>
        <linearGradient id={id+'shadow'} x2=".3" y2="1">
          <stop stopColor="#89a9cb"/><stop offset=".45" stopColor="#46668c"/><stop offset="1" stopColor="#152d4b"/>
        </linearGradient>
        <linearGradient id={id+'solar'} x2="1" y2=".25">
          <stop stopColor="#0c2465"/><stop offset=".32" stopColor="#204ab2"/><stop offset=".6" stopColor="#3885f0"/>
          <stop offset=".8" stopColor="#1b54bc"/><stop offset="1" stopColor="#153784"/>
        </linearGradient>
        <linearGradient id={id+'beam'} x2="0" y2="1">
          <stop stopColor="#8affd6" stopOpacity=".56"/><stop offset="1" stopColor="#66fbd3" stopOpacity=".02"/>
        </linearGradient>
        <pattern id={id+'cells'} width="28" height="22" patternUnits="userSpaceOnUse">
          <rect x=".8" y=".8" width="26.4" height="20.4" rx="2" stroke="#b2d3ff" strokeWidth=".75" fill="none"/>
          <path d="M7 1V21M14 1V21M21 1V21" stroke="#c9eaff" strokeWidth=".42" opacity=".7"/>
        </pattern>
        <clipPath id={id+'globe'}><circle cx="360" cy="935" r="640"/></clipPath>
      </defs>
      <path fill="#081b35" d="M0 0H600V410H0Z"/>
      <ellipse cx="300" cy="146" rx="292" ry="195" fill={paint('space')}/>
      {series(134).map(i => <circle key={i} cx={(i*173+7*i*i)%599} cy={(i*89+11*i*i)%356}
        r={i%13===0 ? 1.1 : .57} fill="#d5eaff" opacity={.18 + (i%8)*.087}/>)}
      <g fill="none" stroke="#9cc8ff" strokeWidth=".8" opacity=".34">
        <path d="M-12 270Q183 98 476 -12" strokeDasharray="3 6"/>
        <path d="M-5 291Q248 68 621 -10"/>
        <path d="M30 485Q235 116 632 78" strokeDasharray="4 7"/>
        <path d="M31 118h10m-5 -5v10m465 98h10m-5 -5v10M141 27h8m-4 -4v8"/>
      </g>
      <circle cx="360" cy="935" r="755" fill={paint('air')}/>
      <circle cx="360" cy="935" r="640" fill={paint('earth')}/>
      <g clipPath={paint('globe')} stroke="#86c8ff" strokeWidth=".78" opacity=".48" fill="none">
        {series(13).map(i => <path key={i} d={`M-30 ${404+i*i*1.9} Q360 ${180+i*i*2} 750 ${404+i*i*1.9}`}/>)}
        {series(24).map(i => <path key={i} d={`M${360+(i-12)*29} 276 q${(i-12)*5-6} 46 ${(i-12)*31-54} 165`}/>)}
      </g>
      <g transform="translate(395 355) rotate(4) scale(1 .29)">
        <circle r="121" fill={paint('spot')}/>
        {[32,61,94].map((r,i) => <circle key={r} r={r} stroke="#71ffdd" strokeWidth={3-i*.55} opacity={1-i*.21} fill="none"/>)}
        <circle r="14" fill="#e4fff5"/>
      </g>
      <path d="M320 208L362 356Q395 366 428 356Z" fill={paint('beam')}/>
      <path d="M320 208L395 355" stroke="#b1ffe3" strokeWidth="1.6"/>
      <g transform="translate(320 208) rotate(-27)" stroke="#79fbd3" strokeWidth="2.3" fill="none">
        {[55,72,89].map(r => <path key={r} d={`M${-r*.5} ${r*.866} A${r} ${r} 0 0 0 ${r*.5} ${r*.866}`}/>)}
      </g>
      <g transform="translate(320 208) scale(.91) translate(-320 -208)">
      {/* Sun-tracking arrays and their central torque tube. */}
      <g transform="matrix(.94 -.345 .59 .79 290 130)">
        <rect x="-96" y="-7" width="192" height="18" fill={paint('shadow')}/>
        <rect x="-96" y="-8" width="192" height="12" fill={paint('metal')}/>
        {[-1,1].map(side => <g key={side} transform={`translate(${side===1 ? 87 : -255} -44)`}>
          <rect x="-3" y="-2" width="174" height="96" fill="#445c86"/>
          <rect x="-3" y="-3" width="174" height="94" fill={paint('metal')}/>
          <rect width="168" height="88" fill={paint('solar')}/>
          <rect width="168" height="88" fill={paint('cells')}/>
          <path d="M56 -2V90M112 -2V90" stroke="#d9edff" strokeWidth="2.5"/>
          <path d="M-2 -3H170" stroke="white" strokeWidth="1.2"/>
          {[0,56,112,168].map(x=><path key={x} d={`M${x-4} -2h8M${x-4} 90h8`} stroke="#617492" strokeWidth="4"/>)}
        </g>)}
      </g>
      {/* Equipment bus, separate radiators, mounting rails and service hatch. */}
      <g transform="translate(290 86)" strokeLinejoin="round">
        <path d="M-78 0L14 -34L78 0L-14 34Z" fill="#e9f2ff" stroke="#fff"/>
        <g transform="matrix(.92 -.34 .8 .425 -78 0)">
          <rect x="7" y="6" width="86" height="67" fill={paint('metal')} stroke="#91b0d0"/>
          {series(8).map(i=><path key={i} d={`M13 ${12+i*7}h49`} stroke="#607da1" strokeWidth="2"/>)}
          <rect x="70" y="11" width="17" height="55" fill="#f1f6ff"/>
        </g>
        <g transform="matrix(.8 .425 0 1 -78 0)">
          <rect width="80" height="94" fill={paint('metal')}/>
          <rect x="6" y="9" width="65" height="76" fill="#415b85" stroke="#fff"/>
          {series(10).map(i=><rect key={i} x="10" y={13+i*7} width="57" height="4" fill="#aec4df"/>)}
          <rect x="16" y="28" width="46" height="32" fill="#152f52"/>
          <path d="M23 43h12m4 0h6m4 0h5" stroke="#75ffe1" strokeWidth="4"/>
        </g>
        <g transform="matrix(.92 -.34 0 1 -14 34)">
          <rect width="100" height="94" fill={paint('shadow')}/>
          <rect x="7" y="9" width="86" height="74" rx="3" fill="#142b4b" stroke="#bdcde1" strokeWidth="2"/>
          <rect x="12" y="13" width="58" height="66" fill={paint('metal')}/>
          <rect x="21" y="22" width="40" height="48" rx="2" fill="#738faf" stroke="#effaff"/>
          <circle cx="41" cy="46" r="16" fill="#102647" stroke="#d2e5ff" strokeWidth="3"/>
          <circle cx="41" cy="46" r="9" fill="#235fb6"/>
          <circle cx="38" cy="42" r="4" fill="#91d5ff"/>
          {series(9).map(i=><rect key={i} x="75" y={16+i*7} width="13" height="3" fill="#7697bd"/>)}
          <path d="M2 2H97M2 90H97" stroke="#dbe8ff" strokeWidth="3"/>
        </g>
        <path d="M-78 94L-14 128L78 94" stroke="#9bb3c9" fill="none" strokeWidth="3"/>
      </g>
      <g transform="translate(320 208) rotate(-27)">
        <rect x="-10" y="-32" width="20" height="28" fill={paint('metal')}/>
        <path d="M-44 6Q0 -48 44 6Z" fill={paint('metal')} stroke="#d2e6fd"/>
        <ellipse rx="44" ry="14" cy="6" fill={paint('shadow')} stroke="#f5faff" strokeWidth="2.5"/>
        <path d="M-34 5L0 33L34 5M0 33V3" stroke="#d4ebff" strokeWidth="2" fill="none"/>
        <circle cy="33" r="5" fill="#9dffe3"/>
      </g>
      </g>
    </svg>
  );
}
