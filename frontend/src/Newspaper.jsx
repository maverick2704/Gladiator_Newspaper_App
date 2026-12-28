import ReaderTools from "./ReaderTools"
import RoleDesk from "./RoleDesk"
import React, {useState, useEffect, useRef} from 'react'
import {useSearchParams, Link} from 'react-router-dom'
import {LockKeyhole, ChevronDown, Search, X, BookOpen, Info} from 'lucide-react'
import {home, useAuth} from './auth'

import {FrontPage, Metric, Alerts, Comparison, Sprint, fmt, number, explain} from './FrontPage'
const coverageNames = {full:'Full', partial:'Partial', none:'No data'}
const groups = {ado_sprint:'Sprint items', burndown:'Burndown', capacity:'Capacity', pull_requests:'Pull requests', commits:'Commits', copilot:'Copilot'}

function TeamPicker({teams, value, choose}) {
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState('')
  const picker = useRef(null)
  useEffect(() => {
    function close(e) {
      if (!picker.current?.contains(e.target) || e.key==='Escape') setOpen(false)
    }
    document.addEventListener('pointerdown',close)
    document.addEventListener('keydown',close)
    return () => {
      document.removeEventListener('pointerdown',close)
      document.removeEventListener('keydown',close)
    }
  },[])
  const options = teams.filter(t=> t.team_name.toLowerCase().includes(search.trim().toLowerCase()))
  return <div className="picker" ref={picker}>
    <button className="team" aria-expanded={open} onClick={()=>{setSearch('');setOpen(!open)}}>
      {teams.find(t=>t.team_key===value)?.team_name || value}<ChevronDown size={16}/>
    </button>
    {open && <div className="menu">
      <div className="field"><Search/><input autoFocus type="search" aria-label="Search teams" placeholder="Search teams" value={search} onChange={e=>setSearch(e.target.value)}/></div>
      <div className="choices">{options.map(t=><button key={t.team_key} aria-pressed={value===t.team_key} onClick={()=>{choose(t.team_key);setOpen(false)}}>
        {t.team_name}<small className={t.coverage.status}>{coverageNames[t.coverage.status]}</small>
      </button>)}{!options.length && <p>No matching teams.</p>}</div>
    </div>}
  </div>
}

function CoverageBanner({coverage}) {
  if (!coverage) return null
  const missing = Object.keys(groups).filter(k=>coverage.sources[k]==='none')
  const partial = Object.keys(groups).filter(k=>coverage.sources[k]==='partial')
  if (!missing.length && !partial.length) return null
  return <aside><Info size={16}/><span><b>Coverage note</b> · This week
    {!!missing.length && ' · Unavailable — '+missing.map(k=>groups[k]).join(', ')}
    {!!partial.length && ' · Incomplete — '+partial.map(k=>groups[k]).join(', ')}
  </span></aside>
}

function sourceUrl(source,index,query) {
  const params = new URLSearchParams(query)
  params.set('edition',source.edition)
  params.set('sheet',source.sheets[index])
  return '/sources/'+source.view+'/'+source.ids[index]+'?'+params
}

function SourceDialog({metric, initial, query, close, paper}) {
  const dialog = useRef(null)
  const ref = metric.coverage_source || metric.source
  const {api} = useAuth()
  const {ids, file} = ref
  const edition=paper.editions.find(e=>e.edition===ref.edition)
  const [filter, setFilter]=useState('')
  const [index, setIndex] = useState(initial)
  const [record, setRecord] = useState(null)
  const [error,setError] = useState('')
  useEffect(()=>{dialog.current.showModal()},[])
  useEffect(()=>{
    const request = new AbortController()
    setRecord(null)
    setError('')
    api(sourceUrl(ref,index,query), {signal:request.signal})
      .then(setRecord).catch(e=>{if (!request.signal.aborted) setError(e.message)})
    return ()=>request.abort()
  },[index,query,ref,api])
  const fields=Object.entries(record||{}).filter(([name,value])=>
    (name.replaceAll('_',' ')+' '+(value??'N/A')).toLowerCase().includes(filter.toLowerCase().trim()))
  return <dialog className="sourceDialog" ref={dialog} aria-label="Source records" onCancel={close}>
    <button className="close" aria-label="Close source" onClick={close}><X/></button>
    <div className="label red">{metric.priority?metric.priority+' priority · Attention details':'Source records'}</div><h2>{metric.label}</h2>
    <div className="explain">
      <strong>{ref.edition} week {metric.value!=null && ' · '+(metric.formatted || number(metric))}</strong>
      <p>{metric.sprint||metric.grain==='snapshot' && 'Snapshot · '+paper.as_of ||
        (edition && edition.start+' – '+edition.end+' UTC')}{paper.team_key && ' · '+paper.team_key}</p>
      <p>{explain(metric)}</p>
      {metric.status && metric.status!=='OK' && <p>{metric.status}</p>}
      {metric.priority && <p>Review the supporting records below to see which items triggered the rule.</p>}
      {metric.coverage_source && <p>No records matched the rule. These records establish coverage.</p>}
    </div>
    <p>{file}</p><code>{ref.sheets[index]} · {ref.view}</code>
    <nav><button disabled={!index} onClick={()=>setIndex(index-1)}>Previous</button>
      <select aria-label="Source record" value={index} onChange={e=>setIndex(Number(e.target.value))}>
        {ids.map((id,i)=><option key={i} value={i}>Row {id} · {i+1} of {ids.length}</option>)}
      </select>
      <button disabled={index===ids.length-1} onClick={()=>setIndex(index+1)}>Next</button>
    </nav>
    <input className="sourceFind" type="search" placeholder="Find a field or value in this record" aria-label="Filter record fields" value={filter} onChange={e=>setFilter(e.target.value)}/>
    {record && !fields.length && <p>No matching fields.</p>}
    {error ? <p role="alert">{error}</p> : record ? <dl>{fields.map(([k,v])=><div key={k}><dt>{k.replaceAll('_',' ')}</dt><dd>{v??'N/A'}</dd></div>)}</dl> : <p>Loading record…</p>}
  </dialog>
}

function Upcoming({lead,query,show}) {
  const {api} = useAuth()
  const [stories,setStories] = useState([])
  useEffect(()=>{
    const controller = new AbortController()
    const {ids} = lead.source
    Promise.all(ids.slice(0,3).map((id,index)=>api(sourceUrl(lead.source,index,query),{signal:controller.signal})))
      .then(items=>{if (!controller.signal.aborted) setStories(items)})
      .catch(()=>setStories([]))
    return ()=>controller.abort()
  },[lead,api,query])
  return <>
    {stories.map((story,i)=><button className="story" key={story.source_row} onClick={()=>show(lead,i)}>
      <span className="label red">Target {fmt(story.target_date.slice(0,10))} · {story.issue_type}</span>
      <span>{story.title} <BookOpen size={14}/></span>
    </button>)}
    {lead.source.ids.length>stories.length && <button className="all" onClick={()=>show(lead)}>Browse all targets →</button>}
  </>
}

function headline(lead, fallback) {
  if (!lead) return fallback
  const n = lead.value
  const plural = n===1 ? '' : 's'
  switch (lead.label) {
    case 'Open items due': return n===1 ? '1 open item targeted for next week' : n+' open items with target dates next week'
    case 'Items completed': return n+' work item'+plural+' completed'
    case 'In progress (snapshot)': return n+' work item'+plural+' in progress'
    case 'PRs opened': return n+' pull request'+plural+' opened'
    case 'PRs merged': return n+' pull request'+plural+' merged'
    default: return fallback
  }
}

function Edition({edition:e, show, query}) {
  const metrics = e.metrics.filter(m=>m.grain!=='sprint')
  const lead = metrics.find(m=>m.value!==null)
  const rest = metrics.filter(m=>m!==lead)
  const missing = rest.filter(m=>m.value===null)
  const available = rest.filter(m=>m.value!==null)
  return <article className={e.edition.toLowerCase()}>
    <div className="sectionhead"><h2>{e.edition} week</h2><time>{fmt(e.start)} – {fmt(e.end)}</time></div>
    <h3>{lead ? <button onClick={()=>show(lead)} title="View headline source">{headline(lead,e.headline)} <BookOpen size={16}/></button> : 'No data for this period'}</h3>
    {lead && lead.status!=='OK' && <small className="stale">{lead.status}</small>}
    {lead && e.edition==='Next' && <Upcoming lead={lead} query={query} show={show}/>}
    {available.slice(0,3).map(m=><Metric key={m.label} metric={m} show={show}/>)}
    {available.length>3 && <details className="more"><summary>More figures</summary>
      {available.slice(3).map(m=><Metric key={m.label} metric={m} show={show}/>)}</details>}
    <Alerts items={e.attention} show={show}/>
    {missing.length>0 && <details className="more"><summary>Data availability</summary>
      {missing.map(m=><Metric key={m.label} metric={m} show={show}/>)}</details>}
  </article>
}

export default function Newspaper({presentation}) {
  const {user,api} = useAuth()
  const [params, setParams] = useSearchParams()
  const scrum = presentation.role==='scrum_master'
  const agile = presentation.role==='agile_team'
  const team = scrum ? params.get('team') || user.default_team : user.team
  const date = params.get('as_of')
  const request = new URLSearchParams()
  if (date) request.set('as_of',date)
  if (scrum) request.set('team',team)
  const query = '?' + request
  const [result,setResult] = useState(null)
  const [error,setError] = useState('')
  const [source,setSource] = useState(null)
  useEffect(()=>{
    const controller = new AbortController()
    const options = {signal:controller.signal}
    setError('')
    setSource(null)
    Promise.all([api('/newspaper/me'+query,options), scrum ? api('/teams'+(date?'?as_of='+encodeURIComponent(date):''),options) : []])
      .then(([paper,teams])=>{
        const rank = {full:0,partial:1,none:2}
        teams.sort((a,b)=>rank[a.coverage.status]-rank[b.coverage.status]||a.team_name.localeCompare(b.team_name))
        if (!controller.signal.aborted) setResult({paper,teams,query})
      }).catch(e=>{if(!controller.signal.aborted) setError(e.message)})
    return ()=>controller.abort()
  },[api,query,scrum,date])
  const paper = result?.query===query ? result.paper : null
  const show = (metric,initial=0)=>setSource({metric,initial})
  return <main>
    <div className="tools">
      {scrum && <TeamPicker teams={result?.teams||[]} value={team} choose={key=>setParams({...date&&{as_of:date},team:key})}/>}
      {agile && <strong><LockKeyhole size={15}/>{user.team}</strong>}
      <label>As of <input aria-label="As of" type="date" value={date||paper?.as_of||''} onChange={e=>setParams({...scrum&&{team},...e.target.value&&{as_of:e.target.value}})}/></label>
      {paper?.insights?.length>0 && <button className="deskLink" onClick={()=>document.getElementById('analysis')?.scrollIntoView()}>Role analysis ↓</button>}
      {paper && <ReaderTools key={query} paper={paper} query={query} show={show} presentation={presentation}/>}
    </div>
    {error && <p role="alert">{error} <Link to={home(user)} reloadDocument>Reset edition</Link></p>}
    {!paper && !error && <p className="loading">Preparing your edition…</p>}
    {paper && <>
      <FrontPage paper={paper} show={show} presentation={presentation}/>
      <div className="columns">{paper.editions.map(e=><Edition key={e.edition} edition={e} query={query} show={show}/>)}</div>
      <RoleDesk key={query} paper={paper} show={show}/>
      <Sprint edition={paper.editions[1]} show={show}/>
      <Comparison teams={paper.comparison} show={show}/>
      <CoverageBanner coverage={paper.coverage}/>
      <div className="hint"><BookOpen size={15}/> Select a headline or number to inspect its source records.</div>
      {source && <SourceDialog paper={paper} {...source} query={query} close={()=>setSource(null)}/>}
    </>}
  </main>
}
