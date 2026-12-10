import {reactive} from 'vue';
export const account=reactive<{user:null|{id:number;username:string;role:string}}>({user:null});
export const cacheKey=(name:string)=>`speakeasy-user-${account.user?.id||0}-${name}`;
