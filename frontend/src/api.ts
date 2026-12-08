const base = import.meta.env.PROD ? "" : (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
export async function api<T>(path:string, token:string="", method="GET", data?:unknown):Promise<T>{
 const res=await fetch(base+path,{method,headers:{"Content-Type":"application/json",...(token?{Authorization:"Bearer "+token}:{})},...(data===undefined?{}:{body:JSON.stringify(data)})});
 if(!res.ok){if(res.status===401&&token)window.dispatchEvent(new Event("fintrack-expired"));const body=await res.json().catch(()=>({}));throw new Error(typeof body.detail==="string"?body.detail:res.status===422?"Please check the entered values.":"Request failed ("+res.status+")");}
 return res.status===204?undefined as T:res.json();
}
export type Kind="income"|"expense";
export type Category={id:number;name:string;kind:Kind};
export type Transaction={id:number;category_id:number;kind:Kind;amount:string;occurred_on:string;description:string|null};
export type Budget={id:number;category_id:number;category_name:string;month:string;amount:string;alert_percent:number;spent:string;remaining:string;spending_percent:string;status:string};
export type Summary={income:string;expenses:string;balance:string;transaction_count:number};
export type Monthly=Summary&{month:string};
export type Breakdown={category_id:number;category:string;amount:string;percentage:string;transaction_count:number};

export async function downloadCsv(path:string,token:string,filename:string){
 const res=await fetch(base+path,{headers:{Authorization:"Bearer "+token}});
 if(!res.ok){if(res.status===401)window.dispatchEvent(new Event("fintrack-expired"));const body=await res.json().catch(()=>({}));throw new Error(typeof body.detail==="string"?body.detail:"Download failed");}
 const url=URL.createObjectURL(await res.blob());
 const a=document.createElement("a");a.href=url;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
