/* Render the actual generation trace without inventing musical explanations. */
function renderExplanation(note, trace, data, index) {
 const host=document.getElementById('explanation');host.replaceChildren();
 document.querySelectorAll('.picked').forEach(e=>e.classList.remove('picked'));
 document.getElementById('note'+index)?.classList.add('picked');
 const el=(tag,text,parent,cls)=>{const n=document.createElement(tag);if(text!==null)n.textContent=text;if(cls)n.className=cls;if(parent)parent.append(n);return n};
 const pitch=m=>m==null?'None':['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][((m%12)+12)%12]+(Math.floor(m/12)-1);
 const roles={root:'Root',b2:'Minor second','2':'Major second',b3:'Minor third','3':'Major third','4':'Perfect fourth',b5:'Diminished fifth','5':'Perfect fifth',b6:'Minor sixth','6':'Major sixth',b7:'Minor seventh','7':'Major seventh'};
 const role=r=>roles[r]||r;
 const card=title=>{const c=el('div',null,host,'explain-card');el('h4',title,c);return c};
 const selected=card('1. Selected note');
 const previous=trace?trace.previous_midi:data.notes[index-1]?.midi_note;
 const movement=previous==null?'First note':note.midi_note===previous?'Repeated note':`${note.midi_note>previous?'Up':'Down'} ${Math.abs(note.midi_note-previous)} semitone(s)`;
 const facts=el('dl',null,selected,'facts');
 const entries=[['Position',`Bar ${note.bar_number} · Beat ${note.beat}`],['Note',`${note.name} · MIDI ${note.midi_note}`],['Chord',note.chord_symbol],['Role',trace?role(trace.selected_role):'Not recorded'],['Previous note',pitch(previous)],['Movement',movement]];
 if(trace?.next_root_pitch_class!=null)entries.push(['Next chord root',pitch(trace.next_root_pitch_class).replace(/-1$/,'')]);
 if(trace?.is_final_note)entries.push(['Phrase ending','Final note']);
 entries.forEach(([key,value])=>{const group=el('div',null,facts);el('dt',key,group);el('dd',value,group)});
 const factors=card('2. Selection factors');
 const labels={beat_multiplier:'Beat preference',register_multiplier:'Register preference',interval_multiplier:'Leap penalty',repeat_multiplier:'Repeat penalty',approach_multiplier:'Approach preference',ending_multiplier:'Ending preference',distance_multiplier:'Distance preference'};
 const showFactors=(candidate,title)=>{
  el('h5',title,factors);
  if(candidate.base_probability!=null)el('div',`Base probability: ${(candidate.base_probability*100).toFixed(2)}%`,factors,'factor');
  let count=0;Object.entries(labels).forEach(([key,label])=>{if(candidate[key]!=null&&candidate[key]!==1){el('div',`${label}: ×${candidate[key].toFixed(3)} (${candidate[key]>1?'increased weight':'reduced weight'})`,factors,'factor');count++}});
  if(!count)el('div','All recorded rule multipliers are neutral (×1).',factors,'factor');
 };
 const alternatives=card('3. Candidates');
 const table=(title,candidates,isSelected,name)=>{
  const sorted=[...candidates].sort((a,b)=>b.final_weight-a.final_weight);const total=sorted.reduce((sum,c)=>sum+c.final_weight,0);
  const wrap=el('div',null,alternatives,'candidate-scroll'),t=el('table',null,wrap);el('caption',title,t);
  const head=el('tr',null,el('thead',null,t));['Candidate','Weight','Within-stage chance','Result'].forEach(x=>el('th',x,head));
  const body=el('tbody',null,t);sorted.forEach(c=>{const picked=isSelected(c),row=el('tr',null,body,picked?'chosen':'');[name(c),c.final_weight.toPrecision(4),total?`${(100*c.final_weight/total).toFixed(2)}%`:'—',picked?'Selected':''].forEach(x=>el('td',x,row))});
 };
 if(!trace){el('p','Random chord tones selects uniformly from available chord-tone pitches. Choose Rule-guided role & octave sampling to inspect weights and candidates.',factors);el('p','Candidate weights are not recorded for Random chord tones.',alternatives)}
 else if(trace.role_candidates){
  el('p','Rule-guided sampling selects a note role first, then an octave for that role. The highest weight is not always selected.',factors);
  showFactors(trace.role_candidates.find(c=>c.role===trace.selected_role),'Stage 1 · Selected role');
  const octave=trace.octave_candidates.find(c=>c.midi_note===trace.selected_midi);
  showFactors(octave,'Stage 2 · Selected octave');
  el('p',`Octave reference: ${pitch(trace.octave_reference_midi)} · Distance: ${octave.distance_semitones} semitone(s).`,factors);
  table('Stage 1 · Roles',trace.role_candidates,c=>c.role===trace.selected_role,c=>role(c.role));
  table('Stage 2 · Octaves of the selected role',trace.octave_candidates,c=>c.midi_note===trace.selected_midi,c=>pitch(c.midi_note));
  el('p','Stage 2 chances are conditional on the selected role; they are not overall note probabilities.',alternatives);
 }else{
  el('p','This method samples from one weighted pool of roles and pitches. The highest weight is not always selected.',factors);
  showFactors(trace.candidates.find(c=>c.midi_note===trace.selected_midi&&c.role===trace.selected_role),'Selected candidate');
  table('Role and pitch candidates',trace.candidates,c=>c.midi_note===trace.selected_midi&&c.role===trace.selected_role,c=>`${pitch(c.midi_note)} · ${role(c.role)}`);
 }
 const details=el('details',null,host);el('summary','View raw data',details);el('pre',JSON.stringify(trace||note,null,2),details);
}
