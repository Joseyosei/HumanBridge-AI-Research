export const CATALOG = [
  {
    "id": "walk",
    "title": "Small group park walk",
    "tags": "walking outdoors nature fitness exercise calm",
    "description": "A gentle walk with a small group; no pressure to talk.",
    "cost": 0,
    "format": "in-person",
    "size": "small"
  },
  {
    "id": "games",
    "title": "Board game café meetup",
    "tags": "games gaming board games puzzles tabletop chess",
    "description": "Structured games make conversation easier.",
    "cost": 5,
    "format": "in-person",
    "size": "small"
  },
  {
    "id": "art",
    "title": "Creative drawing circle",
    "tags": "art drawing painting creative crafts design",
    "description": "Make something alongside others at your own pace.",
    "cost": 0,
    "format": "in-person",
    "size": "small"
  },
  {
    "id": "books",
    "title": "Reading and book club",
    "tags": "reading books literature writing stories",
    "description": "Discuss a shared book with a small group.",
    "cost": 0,
    "format": "online",
    "size": "small"
  },
  {
    "id": "volunteer",
    "title": "Community garden volunteering",
    "tags": "volunteering community gardening nature outdoors helping",
    "description": "Work together on a practical community task.",
    "cost": 0,
    "format": "in-person",
    "size": "small"
  },
  {
    "id": "tech",
    "title": "Beginner coding club",
    "tags": "technology coding programming computers ai learning",
    "description": "Collaborate on beginner-friendly projects.",
    "cost": 0,
    "format": "online",
    "size": "small"
  },
  {
    "id": "music",
    "title": "Community music jam",
    "tags": "music singing instruments performing guitar",
    "description": "Join an informal group of music enthusiasts.",
    "cost": 5,
    "format": "in-person",
    "size": "large"
  },
  {
    "id": "sport",
    "title": "Social badminton session",
    "tags": "sport fitness exercise badminton active",
    "description": "Play recreational doubles with other beginners.",
    "cost": 5,
    "format": "in-person",
    "size": "large"
  },
  {
    "id": "language",
    "title": "Language exchange",
    "tags": "language languages culture conversation learning",
    "description": "Practise a language in a paired conversation.",
    "cost": 0,
    "format": "online",
    "size": "small"
  },
  {
    "id": "coffee",
    "title": "Low-pressure coffee chat",
    "tags": "coffee conversation friends social meeting chat",
    "description": "Meet a few people in a relaxed setting.",
    "cost": 3,
    "format": "in-person",
    "size": "small"
  },
  {
    "id": "photo",
    "title": "Photography walk",
    "tags": "photography camera art outdoors walking",
    "description": "Explore a shared creative interest while walking.",
    "cost": 0,
    "format": "in-person",
    "size": "small"
  },
  {
    "id": "cook",
    "title": "Community cooking class",
    "tags": "food cooking baking learning community",
    "description": "Learn a recipe together in a structured class.",
    "cost": 10,
    "format": "in-person",
    "size": "large"
  }
];
export function tokenize(t){return String(t??"").toLowerCase().match(/[a-z0-9]+/g)||[]}

export function recommend(query, filters={}, items=CATALOG){
const docs=items.map(x=>tokenize(x.title+" "+x.tags+" "+x.description));
const terms=[...new Set(tokenize(query))].filter(t=>!["i","a","the","to","and","for","with","like","want","enjoy","my","some","me","am","is","it","in"].includes(t));
const vocab=[...new Set(docs.flat())]; const idf=t=>1+Math.log((1+docs.length)/(1+docs.filter(d=>d.includes(t)).length));
const vec=(tokens)=>vocab.map(t=>tokens.filter(x=>x===t).length*idf(t));
const q=vec(terms),norm=v=>Math.hypot(...v),qn=norm(q);
return items.map((item,i)=>{const d=vec(docs[i]),dn=norm(d),score=qn&&dn?q.reduce((s,x,j)=>s+x*d[j],0)/(qn*dn):0;return {...item,score,matches:terms.filter(t=>docs[i].includes(t))}})
.filter(x=>(filters.format==="any"||!filters.format||x.format===filters.format)&&(filters.size==="any"||!filters.size||x.size===filters.size)&&(filters.budget==="any"||filters.budget==null||x.cost<=Number(filters.budget)))
.sort((a,b)=>b.score-a.score||a.cost-b.cost||a.id.localeCompare(b.id));}

export function risk(text){const t=String(text).toLowerCase().replace(/[’‘]/g,"'");return /\b(suicid\w*|kill myself|end my life|take my own life|want to die|self[- ]?harm|hurt myself|better off dead|can't go on|cannot go on|don't want to live|do not want to live|not want to be alive|overdose)\b/.test(t)}

export function reply(message,preferences={},items=CATALOG){
if(risk(message))return {kind:"support",text:"I'm sorry things feel this difficult. This prototype cannot assess your safety or provide emergency care. If you are in immediate danger in the UK, call 999 or go to A&E. Samaritans is available on 116 123. If possible, contact someone you trust now.",results:[]};
if(/\b(only friend|love me|be my partner|never leave|don't need anyone|replace my friends)\b/i.test(message))return {kind:"boundary",text:"I'm an AI research prototype, not a friend or partner. You deserve support from real people. We can explore a small step towards human connection when you choose.",results:[]};
const results=recommend([preferences.interests,message].filter(Boolean).join(" "),preferences,items).slice(0,3);
const matched=results.some(x=>x.score>0);
const opening=/\b(lonely|alone|isolated|sad|anxious|nervous|shy)\b/i.test(message)?"Thank you for sharing that. Connecting with others can feel difficult. ":"";
return {kind:"recommendation",text:opening+(results.length?(matched?"Here are some illustrative activities that match your interests. You can review why each was selected and choose a small next step.":"I couldn't find a strong keyword match. These are general examples that fit your selected preferences; try adding a hobby or interest."):"No examples match your filters. You can change them if you wish."),results};}

export function summarize(rows){return ["A","B","C"].map(group=>{const data=rows.filter(x=>x.group===group);const paired=data.filter(x=>Number.isInteger(x.before)&&Number.isInteger(x.after)&&x.before>=1&&x.before<=5&&x.after>=1&&x.after<=5);return {group,n:data.length,paired:paired.length,meanChange:paired.length?paired.reduce((s,x)=>s+x.after-x.before,0)/paired.length:null,accepted:data.filter(x=>x.accepted===true).length};})}
