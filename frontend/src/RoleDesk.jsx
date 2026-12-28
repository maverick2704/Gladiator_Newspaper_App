import React, {useLayoutEffect, useRef, useState} from 'react'
import {ArrowUpRight, BookOpen} from 'lucide-react'
import {fmt, pretty} from './FrontPage'
import './desk.css'

const desks = {
  scrum_master: ['Sprint analysis', 'Oldest overdue work'],
  agile_team: ['Team activity', 'Oldest overdue work'],
  product_manager: ['Product roadmap', 'Open dependencies'],
  devops: ['Engineering activity', 'Awaiting merge'],
  cxo: ['Executive briefing', 'Delivery discrepancies'],
}

const format = (n,unit) => unit==='USD'
  ? n.toLocaleString('en-US',{style:'currency',currency:'USD'})
  : n.toLocaleString('en-US')+(unit==='%'?'%':unit?' '+unit:'')
const nameOf = label => /^\d{4}-\d{2}-\d{2}$/.test(label) ? fmt(label)
  : pretty(label).replaceAll('_',' ').replace(/\bado\b/g,'ADO')

function Bars({panel,open}) {
  const max = Math.max(panel.unit==='%'?100:1,...panel.points.map(p=>p.value))
  return <div className="bars">
    {panel.points.map(p=><button key={p.label} onClick={()=>open(p)}>
      <span>{nameOf(p.label)}</span>
      <span className="rail"><i style={{width:p.value/max*100+'%'}}/></span>
      <b>{format(p.value,panel.unit)}</b>
    </button>)}
  </div>
}

function Trend({panel,open}) {
  const scroll = useRef(null)
  const points = panel.points
  useLayoutEffect(()=>{
    const container = scroll.current
    container.scrollLeft = container.scrollWidth - container.clientWidth
  },[points])
  const start = Date.parse(points[0].label)
  const duration = Date.parse(points.at(-1).label)-start
  const max = Math.max(1,...points.map(p=>p.value))
  const x = p=>duration ? (Date.parse(p.label)-start)/duration*100 : 50
  const y = p=>100-p.value/max*100
  return <>
    <div className="plotScroll" ref={scroll}>
      <div className="plot" style={{minWidth:Math.max(230, duration/86400000*(panel.unit==='USD'?72:52))+'px'}}>
        <svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none">
          {points.slice(1).map((p,i)=>Date.parse(p.label)-Date.parse(points[i].label)===86400000 &&
            <line key={p.label} x1={x(points[i])} y1={y(points[i])} x2={x(p)} y2={y(p)}
              stroke="currentColor" strokeWidth="2" vectorEffect="non-scaling-stroke"/>)}
        </svg>
        {points.map(p=><button key={p.label} style={{left:x(p)+'%'}} onClick={()=>open(p)}>
          <span style={{top:y(p)+'%'}}><b>{format(p.value,panel.unit)}</b></span>
          <time dateTime={p.label}>{fmt(p.label)}</time>
        </button>)}
      </div>
    </div>
    <small>Only recorded dates are shown. Gaps indicate missing observations.</small>
  </>
}

export default function RoleDesk({paper,show}) {
  const [section,title] = desks[paper.role]
  const panels = paper.insights || []
  const [selected,select] = useState('')
  const panel = panels.find(p=>p.title===selected) || panels.find(p=>p.points.length) || panels[0]
  if (!panel) return null
  const risks = paper.followups || []
  const open = point=>show({...point,label:panel.title+' · '+nameOf(point.label),
    formatted:format(point.value,panel.unit)})
  return <section className="desk" id="analysis" aria-label={section}>
    <div className="deskHeading"><h2>{section}</h2><span className="label">As of {fmt(paper.as_of)} · UTC</span></div>
    <div className="deskLayout">
      <div className="graphics">
        <div className="switches" role="group" aria-label="Select chart">
          {panels.map(p=><button key={p.title} aria-pressed={p===panel} onClick={()=>select(p.title)}>{p.title}</button>)}
        </div>
        <div aria-live="polite" key={panel.title}>
          <p>{panel.note}</p>
          {!panel.points.length?<p className="empty">No data for this period</p>:
            panel.kind==='line'?<Trend panel={panel} open={open}/>:<Bars panel={panel} open={open}/>}
        </div>
      </div>
      <section className="brief">
        <h3>{title}</h3>
        {risks.map((a,i)=><button key={i} onClick={()=>show(a)}>
          <span><strong>{a.label}</strong><small>{a.formula}</small></span><ArrowUpRight size={16}/>
        </button>)}
        {!risks.length && <p>No matching records for this date.</p>}
        <small><BookOpen size={14}/> Select a chart value or story to read its sources.</small>
      </section>
    </div>
  </section>
}
