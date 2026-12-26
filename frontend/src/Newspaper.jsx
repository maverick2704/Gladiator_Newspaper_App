import React, {useState, useEffect, useRef} from 'react'
import {useSearchParams, Link} from 'react-router-dom'
import {LockKeyhole, Download, ChevronDown, Search, X, BookOpen, Info} from 'lucide-react'
import {home, useAuth} from './auth'

const fmt = date => new Date(date+'T00:00:00').toLocaleDateString('en-GB',{day:'numeric',month:'short'})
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
  if (!missing.length) return null
  return <aside><Info size={16}/><span><b>Coverage note</b> · Unavailable for this team this week: {missing.map(k=>groups[k]).join(', ')}.</span></aside>
}

function SourceDialog({metric, initial, query, close}) {
  const dialog = useRef(null)
  const {api} = useAuth()
  const {view, ids, file} = metric.source
  const [index, setIndex] = useState(initial)
  const [record, setRecord] = useState(null)
  const [error,setError] = useState('')
  useEffect(()=>{dialog.current.showModal()},[])
  useEffect(()=>{
    const request = new AbortController()
    setRecord(null)
    setError('')
    api('/sources/'+view+'/'+ids[index]+query, {signal:request.signal})
      .then(setRecord).catch(e=>{if (!request.signal.aborted) setError(e.message)})
    return ()=>request.abort()
  },[index,query,view,ids,api])
  return <dialog ref={dialog} aria-label="Source records" onCancel={close}>
    <button className="close" aria-label="Close source" onClick={close}><X/></button>
    <div className="label red">Source records</div><h2>{metric.label}</h2>
    <p>{file}</p><code>{view}</code>
    <nav><button disabled={!index} onClick={()=>setIndex(index-1)}>Previous</button>
      <select aria-label="Source record" value={index} onChange={e=>setIndex(Number(e.target.value))}>
        {ids.map((id,i)=><option key={i} value={i}>Row {id} · {i+1} of {ids.length}</option>)}
      </select>
      <button disabled={index===ids.length-1} onClick={()=>setIndex(index+1)}>Next</button>
    </nav>
    {error ? <p role="alert">{error}</p> : record ? <dl>{Object.entries(record).map(([k,v])=><div key={k}><dt>{k.replaceAll('_',' ')}</dt><dd>{v??'N/A'}</dd></div>)}</dl> : <p>Loading record…</p>}
  </dialog>
}

function Upcoming({lead,query,show}) {
  const {api} = useAuth()
  const [stories,setStories] = useState([])
  useEffect(()=>{
    const controller = new AbortController()
    const {view,ids} = lead.source
    Promise.all(ids.slice(0,3).map(id=>api('/sources/'+view+'/'+id+query,{signal:controller.signal})))
      .then(items=>{if (!controller.signal.aborted) setStories(items)})
      .catch(()=>setStories([]))
    return ()=>controller.abort()
  },[lead,api,query])
  return <>
    {stories.map((story,i)=><button className="story" key={story.source_row} onClick={()=>show(lead,i)}>
      <span className="label red">Due {fmt(story.target_date.slice(0,10))} · {story.issue_type}</span>
      <span>{story.title} <BookOpen size={14}/></span>
    </button>)}
    {lead.source.ids.length>stories.length && <button className="all" onClick={()=>show(lead)}>Browse all due items →</button>}
  </>
}

function headline(lead, fallback) {
  if (!lead) return fallback
  const n = lead.value
  const plural = n===1 ? '' : 's'
  switch (lead.label) {
    case 'Open items due': return n+' open item'+plural+' due next week'
    case 'Items completed': return n+' work item'+plural+' completed'
    case 'In progress (snapshot)': return n+' work item'+plural+' in progress'
    case 'PRs opened': return n+' pull request'+plural+' opened'
    case 'PRs merged': return n+' pull request'+plural+' merged'
    default: return fallback
  }
}

function Edition({edition:e, show, query}) {
  const lead = e.metrics.find(m=>m.value!==null)
  return <article className={e.edition.toLowerCase()}>
    <div className="sectionhead"><h2>{e.edition} week</h2><time>{fmt(e.start)} – {fmt(e.end)}</time></div>
    <h3>{lead ? <button onClick={()=>show(lead)} title="View headline source">{headline(lead,e.headline)} <BookOpen size={17}/></button> : e.headline}</h3>
    {lead && lead.status!=='OK' && <small className="stale">{lead.status}</small>}
    {lead && e.edition==='Next' && <Upcoming lead={lead} query={query} show={show}/>}
    {e.metrics.filter(metric=>metric!==lead).map(metric=><div className="metric" key={metric.label}>
      {metric.value!==null ?
        <button title="View source records" onClick={()=>show(metric)}>
          <span>{metric.label}</span><b>{metric.value.toLocaleString('en-US',{maximumFractionDigits:2})}</b><BookOpen size={15}/>
        </button> : <><span>{metric.label}</span><small>{metric.message}</small></>}
      {metric.status!=='OK' && metric.status!==metric.message && <small>{metric.status}</small>}
    </div>)}
  </article>
}

export default function Newspaper() {
  const {user,api} = useAuth()
  const [params, setParams] = useSearchParams()
  const scrum = user.role==='scrum_master'
  const agile = user.role==='agile_team'
  const team = scrum ? params.get('team') || user.default_team : user.team
  const date = params.get('as_of')
  const request = new URLSearchParams()
  if (date) request.set('as_of',date)
  if (scrum) request.set('team',team)
  const query = '?' + request
  const [result,setResult] = useState(null)
  const [error,setError] = useState('')
  const [source,setSource] = useState(null)
  const [exporting,setExporting] = useState(false)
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
  async function download() {
    setExporting(true)
    try {
      const blob = await api('/export'+query)
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = 'prodify-'+(paper.team_key||user.role)+'-'+paper.as_of+'.html'
      link.click()
      setTimeout(()=>URL.revokeObjectURL(link.href),1000)
    } catch(e){setError(e.message)}
    finally {setExporting(false)}
  }
  return <main>
    <div className="tools">
      {scrum && <TeamPicker teams={result?.teams||[]} value={team} choose={key=>setParams({...date&&{as_of:date},team:key})}/>}
      {agile && <strong><LockKeyhole size={15}/>{user.team}</strong>}
      <label>As of <input aria-label="As of" type="date" value={date||paper?.as_of||''} onChange={e=>setParams({...scrum&&{team},...e.target.value&&{as_of:e.target.value}})}/></label>
      <button className="download" disabled={!paper||exporting} onClick={download}><Download size={16}/>{exporting?'Exporting…':'Export HTML'}</button>
    </div>
    {error && <p role="alert">{error} <Link to={home(user)} reloadDocument>Reset edition</Link></p>}
    {!paper && !error && <p className="loading">Preparing your edition…</p>}
    {paper && <>
      <CoverageBanner coverage={paper.coverage}/>
      <div className="columns">{paper.editions.map(e=><Edition key={e.edition} edition={e} query={query} show={(metric,initial=0)=>setSource({metric,initial})}/>)}</div>
      <div className="hint"><BookOpen size={15}/> Select a headline or number to inspect its source records.</div>
      {source && <SourceDialog {...source} query={query} close={()=>setSource(null)}/>}
    </>}
  </main>
}
