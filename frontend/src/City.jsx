import React from 'react'

const series = (n, draw) => Array.from({length:n}, (_,i) => draw(i))
function Tower({x, w, h, steps}) {
  const cols = Math.max(2, Math.floor(w/8))
  return <g transform={`translate(${x} ${272-h})`} stroke="currentColor" strokeWidth="1.4" fill="var(--paper)">
    {steps && <path d={`M4 0v-12h6v-12h${w-20}v12h6V0Z M${w/2} -24v-27`}/>}
    <rect width={w} height={h}/>
    <rect x={w*.69} width={w*.31} height={h} fill="url(#hatch)"/>
    <path d={`M-2 1h${w+4}M-2 4h${w+4}M1 9h${w-2}`}/>
    {series(cols,i => <path key={i} strokeWidth={i%2?3:2.2} strokeDasharray="5 4" d={`M${(i+.5)*w/cols} 13V${h}`}/>)}
  </g>
}
export default function City() {
  return <svg className="city" viewBox="0 0 620 342" aria-hidden="true">
    <defs>
      <pattern id="hatch" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M-1 1L1-1M0 4L4 0M3 5L5 3" stroke="currentColor" strokeWidth="1.5"/></pattern>
      <pattern id="lines" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 2h4" stroke="var(--paper)" strokeWidth=".8"/></pattern>
    </defs>
    <circle cx="332" cy="139" r="115" fill="var(--red)"/>
    <circle cx="332" cy="139" r="115" fill="url(#lines)"/>
    <g fill="var(--paper)" stroke="currentColor" strokeWidth="1.2">
      <path d="M34 121h227q-10-12-35-12-12-19-25-13-24-39-55-3-19-7-32 13-15-5-35 8Z M363 95h222l-39-6q-6-12-33-10-10-32-39-26-24 0-32 24-23-8-34 10Z"/>
      <path d="M70 126h140m6 0h25M118 131h104m192-31h129m-109 5h74M111 113h75m-54-5h24m311-24h60m-48-5h21"/>
    </g>
    <g fill="none" stroke="currentColor" strokeWidth="2.3">
      <path d="M62 66q10-3 18 6 4-10 16-13M107 46q8 0 14 6 2-7 12-9M527 141q13-1 18 7 6-9 18-9M455 127q10-2 16 5 5-9 13-10"/>
    </g>
    {series(30,i=><rect key={i} x={i*20+9} y={158+(i*43)%65} width="21" height="100" fill="url(#hatch)"/>)}
    {[[8,46,67],[48,36,111],[79,49,78],[127,40,118],[173,60,83],[218,53,164,1],[263,39,126],[296,58,194,1],[352,35,137],[386,46,89],[428,38,124,1],[462,49,105],[510,51,74],[555,40,103],[590,24,81],[171,50,63],[247,54,77],[335,31,79],[385,67,64]].map(([x,w,h,steps])=><Tower key={x} {...{x,w,h,steps}}/>)}
    <path fill="var(--paper)" d="M0 259h620v91H0z"/>
    {series(117,i=><path key={i} d={`M${(i*89)%565+10} ${266+(i*19)%62}h${9+(i*5)%38}`} stroke="currentColor" strokeWidth={i%4===0?2:.8}/>)}
    <g stroke="currentColor" fill="none">
      <path strokeWidth="3" d="M3 203Q84 195 132 98Q244 305 492 150Q560 213 618 210"/>
      {series(29,i=><path key={i} d={`M${132+i*12.8} ${98+414*i/28-362*(i/28)**2}V244`}/>)}
      <path strokeWidth="13" d="M0 240L620 248"/>
      <path strokeWidth="2" d="M0 228L620 236"/>
      <path stroke="var(--paper)" strokeDasharray="6 4" strokeWidth="3" d="M0 240L620 248"/>
      {[[132,90,1],[492,142,.78]].map(([x,y,s])=><g key={x} transform={`translate(${x} ${y}) scale(${s})`}>
        <path fill="currentColor" d="M-25 201v-22h5V0h8v9h24V0h8v179h5v22Zm15-59h20V46Q0 19-10 46Z" fillRule="evenodd"/>
        <path stroke="var(--paper)" strokeWidth="2" d="M-16 4v169M14 4v169M-11 15h23m-23 6h23m-23 6h23M-18 184h36M-18 190h36"/>
      </g>)}
    </g>
  </svg>
}
