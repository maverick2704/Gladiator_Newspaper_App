import React, {useEffect, useRef, useState} from 'react'
import {ArrowUpRight, BookOpen, Download, X} from 'lucide-react'
import {roles, useAuth} from './auth'
import {explain, number} from './FrontPage'
import './readerTools.css'

const guides = {
  cxo: ['Executive briefing','Compare delivery against commitments, review backlog and technical debt, and follow Copilot costs. Each team’s comparison includes its data coverage. Billing groups can include multiple teams.'],
  devops: ['Engineering report','Track requests opened and merged, review delays, repository commits and AI usage. A request can open and merge in different weeks. Commit counts cover entire sprints.'],
  product_manager: ['Product roadmap','Review feature and story delivery, overdue targets, predecessor links and releases. A release label identifies linked work. It does not establish a launch date.'],
  scrum_master: ['Sprint report','Select a team to follow burndown, daily capacity, changes in scope and process checks. Planned daily hours do not account for leave.'],
  agile_team: ['Team report','See your assigned team’s open work, completed items, pull requests and Copilot activity. Engineering and AI figures require a team mapping.'],
}
const tabs = ['Role guide','Data status','Sources','Attention']
const names = {ado_sprint:'Sprint work',burndown:'Burndown',capacity:'Capacity',pull_requests:'Pull requests',copilot:'Copilot',commits:'Commits'}

function Guide({paper,change}) {
  const [title,description] = guides[paper.role]
  return <div className="guide">
    <h3>{title}</h3><p>{description}</p>
    <h4>What each week includes</h4>
    {paper.editions.map(e=><div className="guideLine" key={e.edition}>
      <b>{e.edition}</b><span>{e.start} – {e.end}</span>
    </div>)}
    <p>Weeks run Monday through Sunday in UTC. Current activity stops at the selected date. Next week uses open work with recorded target dates. The extract cannot reconstruct past open states.</p>
    <p>SP means story points, an estimate of work size. PR means pull request. Snapshots show the latest known state.</p>
    <h4>Sources for this role</h4>
    <p>{paper.datasets.map(d=>d.title).join(' · ')}</p>
    <button className="all" onClick={()=>change('Data status')}>Check coverage and dates <ArrowUpRight size={15}/></button>
  </div>
}

function DataStatus({paper}) {
  return <div className="guide">
    {paper.coverage && <>
      <h3>Current team coverage</h3>
      <p>Full team coverage means all six sources have records. Individual daily feeds can still have gaps.</p>
      {Object.entries(paper.coverage.sources).map(([key,status])=>
        <div className="guideLine" key={key}><span>{names[key]} {status!=='none' && ' · '+paper.coverage.observed[key].join(', ')}</span>
          <b className={status}>{status==='none'?'No data':status==='full'?'Full':'Partial'}</b></div>)}
    </>}
    <h3>Data checks</h3>
    <p>Counts cover distinct records in each accessible view. Some views include multiple weeks or the full extract. Their counts overlap.</p>
    <p>Checks cover source references, activity dates and available data quality flags. Dates show recorded activity, not the time of import.</p>
    {paper.datasets.map(d=><details key={d.view} className="dataset">
      <summary>{d.title} · {d.rows} rows
        <span className={d.latest && d.latest<paper.as_of?'red':''}>{d.status}</span>
        {!!Object.keys(d.issues).length && <span className="red">Review data warnings</span>}
      </summary>
      <p>{d.files.join(', ') || 'No source records in this view'}</p>
      <code>{d.view}</code>
      {d.fields.length>0 && <p>Activity fields · {d.fields.join(', ')}</p>}
      {Object.entries(d.issues).map(([label,n])=><div className="guideLine" key={label}><span>{label}</span><b>{n}</b></div>)}
      {d.rows>0 && !Object.keys(d.issues).length && <p>No issues detected in the checks above.</p>}
    </details>)}
  </div>
}

function Index({paper,alerts,show}) {
  const [text,setText] = useState('')
  const [edition,select] = useState('')
  const items = paper.editions.flatMap(e=>alerts ? e.attention : e.metrics)
  if (!alerts) {
    for (const panel of paper.insights) {
      for (const p of panel.points) items.push({...p,label:panel.title+' · '+p.label,
        formatted:[p.value,panel.unit].join(' ')})
    }
    items.push(...paper.followups)
    for (const row of paper.comparison||[]) {
      if (row.source.ids.length) items.push({label:row.team_name+' · Delivery comparison', source:row.source,formula:row.sprints})
    }
  }
  const filtered = items.filter(item=>
    (!edition || item.source.edition===edition) &&
    [item.label,item.source.view,item.source.file,item.source.sheets.join(' '),item.rule,item.priority]
      .join(' ').toLowerCase().includes(text.trim().toLowerCase()))
  return <div className="catalog">
    <div className="find">
      <input type="search" placeholder={alerts?'Find a rule or priority':'Find a figure, file or sheet'} aria-label="Search records" value={text} onChange={e=>setText(e.target.value)}/>
      <select aria-label="Filter by edition" value={edition} onChange={e=>select(e.target.value)}>
        <option value="">All editions</option>{paper.editions.map(e=><option key={e.edition}>{e.edition}</option>)}
      </select>
    </div>
    {!filtered.length && <p>{text?'No matches. Try a different search.':'No matching items in this edition.'}</p>}
    {filtered.map((item,i)=>{
      const ref = item.coverage_source || item.source
      return <button key={i} disabled={!ref.ids.length} onClick={()=>show(item)}>
        <span><small className={item.priority==='high'?'red':''}>{ref.edition} · {alerts?item.priority+' priority':ref.file||'No data for this period'}</small>
          <strong>{item.label}</strong>
          {alerts && <small>{explain(item)}</small>}</span>
        {item.value!=null && <b>{item.formatted||number(item)}</b>}
        {!!ref.ids.length && <ArrowUpRight size={16}/>}
      </button>
    })}
  </div>
}

function Preview({paper,query}) {
  const {api}=useAuth()
  const [url,setUrl]=useState('')
  const [error,setError]=useState(false)
  useEffect(()=>{
    const request = new AbortController()
    let file
    api('/export'+query,{signal:request.signal}).then(blob=>{
      if (!request.signal.aborted) {
        file=URL.createObjectURL(blob)
        setUrl(file)
      }
    }).catch(()=>{if (!request.signal.aborted) setError(true)})
    return ()=>{request.abort(); if(file) URL.revokeObjectURL(file)}
  },[api,query])
  if (error) return <p role="alert">Could not prepare the export. Close the preview and try again.</p>
  if (!url) return <p role="status">Preparing the HTML edition…</p>
  return <>
    <iframe title="Newspaper preview" src={url} sandbox=""/>
    <a className="download" href={url} download={'prodify-'+(paper.team_key||paper.role)+'-'+paper.as_of+'.html'}>
      <Download size={16}/> Download HTML</a>
  </>
}

export default function ReaderTools({paper,query,show}) {
  const [tab,change]=useState('')
  const dialog=useRef(null)
  const preview=tab==='Export preview'
  useEffect(()=>{
    if(tab && !dialog.current.open) dialog.current.showModal()
    if(tab) dialog.current.scrollTop=0
  },[tab])
  return <>
    <button className="readerGuide" onClick={()=>change('Role guide')}><BookOpen size={16}/>Reader guide</button>
    <button className="download" onClick={()=>change('Export preview')}><Download size={16}/>Preview &amp; export</button>
    {tab && <dialog ref={dialog} className={preview?'publication':'readerTools'} aria-label={tab} onCancel={()=>change('')}>
      <button className="close" aria-label="Close reader tools" onClick={()=>change('')}><X/></button>
      <div className="label red">{roles[paper.role]} · {paper.as_of}</div>
      <h2>{preview?tab:paper.team_key||'Reader guide'}</h2>
      {preview?<Preview query={query} paper={paper}/>:<>
        <div className="switches">{tabs.map(t=>
          <button key={t} aria-pressed={t===tab} onClick={()=>change(t)}>{t}</button>)}</div>
        {tab==='Role guide' && <Guide paper={paper} change={change}/>}
        {tab==='Data status' && <DataStatus paper={paper}/>}
        {(tab==='Sources'||tab==='Attention') && <Index key={tab} paper={paper} alerts={tab==='Attention'} show={show}/>}
      </>}
    </dialog>}
  </>
}
