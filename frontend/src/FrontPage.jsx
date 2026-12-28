import React, {useState} from 'react'
import {ArrowUpRight, BookOpen, ChevronDown, Flag} from 'lucide-react'
import City from './City'

export const fmt = date => new Date(date+'T00:00:00').toLocaleDateString('en-GB',{day:'numeric',month:'short'})
const titles = {scrum_master:'Sprint report', agile_team:'Team report', devops:'Engineering report', cxo:'Executive report', product_manager:'Product report'}
const names = {
  'Items completed':'Work items completed',
  'Open items due':'Open items with target dates',
  'In progress (snapshot)':'In progress',
  'PRs merged':'Pull requests merged',
  'PRs opened':'Pull requests opened',
}
const explanations = {
  'Upcoming work has not started':'Work is still waiting to start with a target date next week.',
  'Large PRs':'More than 5,000 lines changed in a newly opened pull request.',
  'Self-merged PRs':'The author merged their own pull request.',
  'Merged without recorded approval':'No approval was recorded before the merge.',
  'Remaining work increased':'More story points remain than at the previous reading in this sprint.',
}
export function explain(item) {
  const text = item.rule || item.formula || ''
  return explanations[item.label] || text
    .replace('review_time_hrs > 24','Review took more than 24 hours')
    .replace('cycle_time_hrs > 48','Opening to merge took more than 48 hours')
    .replace('human_pickup_time_hrs > 24','The wait for a human review exceeded 24 hours')
    .replace('status_group = ', 'Status is ')
    .replaceAll('_',' ')
}
export const pretty = label => names[label] || label.replace(/^Sprint \d+ · /,'').replace(/ \((USD|%)\)/,'')
export function number(m) {
  if (m.value == null) return '—'
  const money = m.label.includes('(USD)')
  return (money?'$':'') + m.value.toLocaleString('en-US',{minimumFractionDigits:money?2:0,maximumFractionDigits:2}) +
    (m.label.includes('(%)')?'%':'')
}

function storyFor(role, edition) {
  const find = label => edition.metrics.find(m=>m.label===label && m.value!=null)
  const late = find('Overdue open items')
  const merged = find('PRs merged')
  const done = find('Items completed')
  const active = find('In progress (snapshot)')
  const product = find('Features and stories completed')
  const plural = n=>n===1?'':'s'
  if (role==='devops' && merged)
    return [merged, merged.value+' pull request'+plural(merged.value)+' merged this week']
  if (late?.value>1 && role==='product_manager')
    return [late, late.value+' open features and stories are past target']
  if (role==='cxo' && done)
    return [done, done.value+' work item'+plural(done.value)+' completed across teams']
  if (late?.value)
    return [late, late.value+' open item'+plural(late.value)+' past target']
  if (active?.value) return [active, active.value+' work item'+plural(active.value)+' in progress']
  if (product) return [product, product.value+' features and stories completed']
  if (done) return [done, done.value+' work item'+plural(done.value)+' completed this week']
  const other = edition.metrics.find(m=>m.value!==null && m.grain!=='sprint')
  return other ? [other, pretty(other.label)+' · '+number(other)] : []
}

function WeeklyChart({paper, show}) {
  const [past,current] = paper.editions
  const [selection,select] = useState('')
  const pairs = current.metrics.filter(m=>m.grain==='weekly' && m.value!=null)
    .map(m=>[past.metrics.find(p=>p.label===m.label && p.value!=null),m]).filter(pair=>pair[0])
  const pair = pairs.find(p=>p[0].label===selection) || pairs[0]
  if (!pair) return <section className="chart"><div className="label">Weekly comparison</div>
    <p>Both weeks need a recorded value for the same measure.</p></section>
  const max = Math.max(1,...pair.map(m=>m.value))
  return <section className="chart">
    <div className="label">By the numbers</div>
    <div className="measure">
      <select aria-label="Compare weekly metrics" value={pair[0].label} onChange={e=>select(e.target.value)}>
        {pairs.map(([m])=><option key={m.label} value={m.label}>{pretty(m.label)}</option>)}
      </select><ChevronDown size={16}/>
    </div>
    {pair.map((m,i)=><button key={m.source.edition} onClick={()=>show(m)} title="Inspect underlying records">
      <span>{i?'This week to date':'Past week'} <b>{number(m)}</b></span>
      <span className="track"><i style={{width:m.value/max*100+'%'}}/></span>
    </button>)}
    <small>Through {fmt(paper.as_of)} · UTC{pair[1].status!=='OK' && ' · '+pair[1].status}</small>
  </section>
}

export function FrontPage({paper,show}) {
  const current = paper.editions[1]
  const [lead,title] = storyFor(paper.role,current)
  const secondary = current.metrics.find(m=>m!==lead && m.value>0 && m.grain!=='sprint' &&
    ['PRs opened','In progress (snapshot)','Overdue open items','Features and stories completed','Items completed','Open predecessor links'].includes(m.label))
  return <section className="front">
    <div className="topStory">
      <div className="label red"><span className="dash"/>{titles[paper.role]}</div>
      <h1>{lead ? <button onClick={()=>show(lead)}>{title} <ArrowUpRight size={22}/></button> : 'No data for this period'}</h1>
      {secondary && <button className="deck" onClick={()=>show(secondary)}>{pretty(secondary.label)} · {number(secondary)} <BookOpen size={15}/></button>}
      {lead && lead.status!=='OK' && <small>{lead.status}</small>}
    </div>
    <City/>
    <WeeklyChart paper={paper} show={show}/>
  </section>
}

export function Metric({metric:m,show}) {
  return <div className="metric">
    {m.value!==null ? <button title="View source records" onClick={()=>show(m)}>
      <span>{pretty(m.label)}</span><b>{number(m)}</b><BookOpen size={14}/>
    </button> : <><span>{pretty(m.label)}</span><small>{m.message}</small></>}
    {m.missing>0 && <button className="excluded" onClick={()=>show({source:m.missing_source,label:'Missing values · '+pretty(m.label)})}>{m.missing} missing values excluded</button>}
    {m.status!=='OK' && m.status!==m.message && <small>{m.status}</small>}
  </div>
}

export function Alerts({items,show}) {
  if (!items.length) return null
  return <section className="alerts">
    <div className="label"><Flag size={13}/>Needs attention</div>
    {items.map((a,i)=><button key={i} onClick={()=>show(a)}>
      <span><strong>{a.label}</strong><small>{explain(a)}</small></span><ArrowUpRight size={16}/>
    </button>)}
  </section>
}

export function Sprint({edition, show}) {
  const rows = edition.metrics.filter(m=>m.grain==='sprint')
  if (!rows.length) return null
  return <section className="sprint">
    <h2>{rows[0].sprint} overview</h2>
    <p>Figures cover the sprint as a whole. SP means story points.</p>
    <div>{rows.map(m=><Metric key={m.label} metric={m} show={show}/>)}</div>
  </section>
}

export function Comparison({teams,show}) {
  const [search,setSearch] = useState('')
  if (!teams) return null
  const matching = teams.filter(t=>t.team_name.toLowerCase().includes(search.trim().toLowerCase()))
  return <details className="comparison">
    <summary>Team delivery comparison</summary>
    <p>Efficiency and value reflect each team’s reported sprints. Weekly coverage counts sources with any data through the selected date. Expand a count to see gaps.</p>
    <input type="search" aria-label="Filter team comparison" placeholder="Find a team" value={search} onChange={e=>setSearch(e.target.value)}/>
    <div className="scroll"><table><thead><tr><th>Team</th><th>Efficiency</th><th>Value delivered</th><th>Weekly coverage</th></tr></thead>
      <tbody>{matching.map(t=><tr key={t.team_key}>
        <th>{t.team_name}</th>
        {['efficiency','value_delivered'].map(k=><td key={k}>{t[k]==null?'No data':
          <button onClick={()=>show({source:t.source,label:t.team_name,formula:t.sprints})}>{t[k]}% <BookOpen size={14}/></button>}</td>)}
        <td><details><summary>{Object.values(t.coverage.sources).filter(v=>v!=='none').length}/{Object.keys(t.coverage.sources).length} sources</summary>
          {Object.entries(t.coverage.sources).map(([k,v])=><div key={k}>{k.replaceAll('_',' ')} · {v}
            {v!=='none' && ' · '+t.coverage.observed[k].join(', ')}</div>)}</details></td>
      </tr>)}</tbody></table></div>
    {!matching.length && <p>No matching teams.</p>}
  </details>
}
