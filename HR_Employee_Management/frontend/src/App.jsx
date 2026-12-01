import React, {useEffect,useState} from 'react';
import api from './api';

function Login({onLogin}) {
 const [username,setUsername]=useState(''); const [password,setPassword]=useState(''); const [error,setError]=useState('');
 async function submit(e){e.preventDefault();setError('');try{const r=await api.post('auth/login/',{username,password});localStorage.setItem('access',r.data.access);localStorage.setItem('refresh',r.data.refresh);onLogin();}catch(err){setError(JSON.stringify(err.response?.data||'Cannot connect to API'));}}
 return <div className="login"><form onSubmit={submit}><h1>HR Portal</h1><p>Sign in to your account</p><input placeholder="Username" value={username} onChange={e=>setUsername(e.target.value)} required/><input type="password" placeholder="Password" value={password} onChange={e=>setPassword(e.target.value)} required/><button>Sign in</button>{error&&<small>{error}</small>}</form></div>
}
export default function App(){
 const [logged,setLogged]=useState(!!localStorage.getItem('access')); const [page,setPage]=useState('Dashboard'); const [data,setData]=useState(null); const [error,setError]=useState('');
 async function load(){setError('');try{let path=page==='Dashboard'?'dashboard/':page.toLowerCase()+'/';const r=await api.get(path);setData(r.data);}catch(e){setData(null);setError(JSON.stringify(e.response?.data||'Unable to load data'));}}
 useEffect(()=>{if(logged)load();},[logged,page]);
 if(!logged)return <Login onLogin={()=>setLogged(true)}/>;
 const logout=()=>{localStorage.clear();setLogged(false);};
 const list=Array.isArray(data)?data:(data?.results||[]);
 return <div className="layout"><aside><h2>HR Manager</h2>{['Dashboard','Departments','Employees','Attendance','Leaves','Payroll'].map(x=><button className={page===x?'active':''} onClick={()=>setPage(x)}>{x}</button>)}<button onClick={logout}>Log out</button></aside><main><header><div><h1>{page}</h1><p>Human resources overview</p></div><button onClick={load}>Refresh</button></header>
 {error&&<div className="error">{error}<p>Ensure backend is running and your account has permission for this section.</p></div>}
 {page==='Dashboard'&&data&&<div className="cards">{[['Employees',data.total_employees],['Active',data.active_employees],['Inactive',data.inactive_employees],['Departments',data.total_departments],['Pending leave',data.pending_leave_requests],['Approved leave',data.approved_leave_requests],['Present today',data.employees_present_today],['Absent today',data.employees_absent_today],['Monthly payroll',data.payroll_total_for_month]].map(([k,v])=><article><span>{k}</span><strong>{v??0}</strong></article>)}</div>}
 {page!=='Dashboard'&&data&&<div className="panel"><pre>{JSON.stringify(list.length?list:data,null,2)}</pre></div>}
 <p className="hint">API data is loaded from your Django REST backend. Use Postman or Django Admin for full record creation and workflow actions.</p>
 </main></div>
}
