<script setup lang="ts">
defineProps<{kind:string;color?:string}>();
</script>
<template>
<svg viewBox="0 0 640 370" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" class="lesson-art">
 <rect width="640" height="370" :fill="color||'#c7d8c4'"/><circle cx="490" cy="50" r="175" fill="#ffffff" opacity=".2"/><path d="M0 315 Q180 250 360 320T640 300V370H0" fill="#fff" opacity=".2"/>
 <template v-if="kind==='coffee'||kind==='meal'">
  <rect x="380" y="36" width="190" height="190" rx="90" fill="var(--art-paper)"/><path d="M475 36V226M380 135H570" stroke="#b2bfa4" stroke-width="8"/>
  <rect x="60" y="105" width="135" height="105" rx="7" fill="var(--art-forest)"/><path d="M80 135H170M80 155H146M80 175H163" stroke="#d1dec6" stroke-width="4"/>
  <path d="M181 267Q180 179 240 174Q300 179 305 267" fill="var(--art-forest)"/><circle cx="242" cy="136" r="40" fill="#dba77e"/><path d="M201 133Q195 76 253 91Q284 93 283 133L266 117L229 121Z" fill="#303d35"/>
  <path d="M225 182L242 211L261 182L279 280H205Z" fill="#e7d4ac"/>
  <rect x="0" y="270" width="640" height="100" fill="var(--art-wood)"/><rect x="0" y="270" width="640" height="13" fill="#d3aa80"/>
  <path d="M345 208H411L402 268H355Z" fill="#fbf6e9"/><rect x="340" y="201" width="76" height="13" rx="5" fill="#657d64"/><path d="M373 191L382 160" stroke="#fbf6e9" stroke-width="4"/>
  <ellipse cx="484" cy="292" rx="62" ry="12" fill="#f8e7ca"/><path v-if="kind==='meal'" d="M449 287Q480 243 519 288" fill="#b26747"/>
  <path d="M77 272V223M78 244Q28 227 41 202Q76 207 78 244M78 237Q120 208 127 230Q105 250 78 251" fill="#4a6e50" stroke="#4a6e50" stroke-width="5"/>
 </template>
 <template v-else-if="kind==='calendar'||kind==='people'">
  <circle cx="485" cy="105" r="52" fill="#fff2d2"/><rect x="400" y="155" width="170" height="120" rx="8" fill="#a77f74" opacity=".5"/>
  <path d="M135 320Q130 210 202 205Q270 212 270 320" fill="#556d60"/><circle cx="201" cy="167" r="43" fill="#dcaa87"/><path d="M157 165Q145 105 207 112Q255 118 244 164L221 143L166 146Z" fill="#493d38"/>
  <path d="M345 320Q336 210 408 205Q480 212 481 320" fill="#a75f48"/><circle cx="408" cy="167" r="43" fill="#efc09e"/><path d="M362 169Q352 105 410 110Q463 110 453 184L435 143L379 147L373 188Z" fill="#5a4237"/>
  <rect x="265" y="96" width="83" height="58" rx="18" fill="#fff8e8"/><path d="M282 149L279 169L302 151" fill="#fff8e8"/><circle cx="286" cy="124" r="4" fill="#ae9a7c"/><circle cx="307" cy="124" r="4" fill="#ae9a7c"/><circle cx="328" cy="124" r="4" fill="#ae9a7c"/>
  <path d="M70 320H570" stroke="#8a705e" stroke-width="13" stroke-linecap="round"/>
 </template>
 <template v-else>
  <rect x="58" y="40" width="210" height="170" rx="10" fill="#eef1df"/><path d="M163 40V210M58 124H268" stroke="#9aa9a1" stroke-width="7"/><path d="M60 190L120 115L170 165L226 85L266 192" fill="#b5c5b4"/>
  <path d="M363 291Q350 181 420 176Q491 182 499 291" fill="var(--art-forest)"/><circle cx="420" cy="138" r="40" fill="#dbac8c"/><path d="M380 137Q365 83 422 89Q469 92 461 140L441 115L393 120Z" fill="#3b4544"/>
  <rect x="50" y="280" width="540" height="22" rx="6" fill="var(--art-wood)"/><path d="M100 302V370M540 302V370" stroke="#8c705e" stroke-width="12"/>
  <path d="M180 280L157 198H302L324 280Z" fill="#6c8584"/><circle cx="241" cy="237" r="9" fill="#c3d2c4"/><rect x="340" y="244" width="38" height="36" rx="5" fill="var(--art-paper)"/>
 </template>
</svg>
</template>
