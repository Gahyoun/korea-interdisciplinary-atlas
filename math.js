'use strict';
// Formulas compiled from LaTeX with latex2mathml. Only numeric fields vary by view.
const notation = {
 "flag": ["D_i=\\mathbf{1}\\{\\exists\\, a,b\\in F_i,\\ \\{a,b\\}\\in E\\}", "<math xmlns=\"http://www.w3.org/1998/Math/MathML\" display=\"block\"><mrow><msub><mi>D</mi><mi>i</mi></msub><mo>&#x0003D;</mo><mrow><mn mathvariant=\"bold\">1</mn></mrow><mo stretchy=\"false\">&#x0007B;</mo><mo>&#x02203;</mo><mspace width=\"0.167em\" /><mi>a</mi><mo>&#x0002C;</mo><mi>b</mi><mo>&#x02208;</mo><msub><mi>F</mi><mi>i</mi></msub><mo>&#x0002C;</mo><mtext>&#x000A0;</mtext><mo stretchy=\"false\">&#x0007B;</mo><mi>a</mi><mo>&#x0002C;</mo><mi>b</mi><mo stretchy=\"false\">&#x0007D;</mo><mo>&#x02208;</mo><mi>E</mi><mo stretchy=\"false\">&#x0007D;</mo></mrow></math>"],
 "pool": [
  "p=\\frac{M}{N}=\\frac{!M!}{!N!}\\approx !p!\\%",
  "<math xmlns=\"http://www.w3.org/1998/Math/MathML\" display=\"block\"><semantics><mrow><mi>p</mi><mo>&#x0003D;</mo><mfrac><mrow><mi>M</mi></mrow><mrow><mi>N</mi></mrow></mfrac><mo>&#x0003D;</mo><mfrac><mrow><mn>!M!</mn></mrow><mrow><mn>!N!</mn></mrow></mfrac><mo>&#x02248;</mo><mn>!p!</mn><mi>&#x00025;</mi></mrow><annotation encoding=\"application/x-tex\">p=\\frac{M}{N}=\\frac{!M!}{!N!}\\approx !p!\\%</annotation></semantics></math>"
 ],
 "basis": [
  "N_g=|P_g|,\\quad M_g=\\sum_{i\\in P_g} D_i,\\quad p_g=\\frac{M_g}{N_g}",
  "<math xmlns=\"http://www.w3.org/1998/Math/MathML\" display=\"block\"><semantics><mrow><msub><mi>N</mi><mi>g</mi></msub><mo>&#x0003D;</mo><mo stretchy=\"false\">&#x0007C;</mo><msub><mi>P</mi><mi>g</mi></msub><mo stretchy=\"false\">&#x0007C;</mo><mo>&#x0002C;</mo><mspace width=\"1em\" /><msub><mi>M</mi><mi>g</mi></msub><mo>&#x0003D;</mo><munder><mo>&#x02211;</mo><mrow><mi>i</mi><mo>&#x02208;</mo><msub><mi>P</mi><mi>g</mi></msub></mrow></munder><msub><mi>D</mi><mi>i</mi></msub><mo>&#x0002C;</mo><mspace width=\"1em\" /><msub><mi>p</mi><mi>g</mi></msub><mo>&#x0003D;</mo><mfrac><mrow><msub><mi>M</mi><mi>g</mi></msub></mrow><mrow><msub><mi>N</mi><mi>g</mi></msub></mrow></mfrac></mrow><annotation encoding=\"application/x-tex\">N_g=|P_g|,\\quad M_g=\\sum_{i\\in P_g} D_i,\\quad p_g=\\frac{M_g}{N_g}</annotation></semantics></math>"
 ],
 "multiple": [
  "\\frac{M_U}{M_R}=\\frac{!uM!}{!rM!}\\approx !ratio!",
  "<math xmlns=\"http://www.w3.org/1998/Math/MathML\" display=\"block\"><semantics><mrow><mfrac><mrow><msub><mi>M</mi><mi>U</mi></msub></mrow><mrow><msub><mi>M</mi><mi>R</mi></msub></mrow></mfrac><mo>&#x0003D;</mo><mfrac><mrow><mn>!uM!</mn></mrow><mrow><mn>!rM!</mn></mrow></mfrac><mo>&#x02248;</mo><mn>!ratio!</mn></mrow><annotation encoding=\"application/x-tex\">\\frac{M_U}{M_R}=\\frac{!uM!}{!rM!}\\approx !ratio!</annotation></semantics></math>"
 ],
 "university": [
  "p_U=\\frac{!uM!}{!uN!}\\approx !uRate!\\%",
  "<math xmlns=\"http://www.w3.org/1998/Math/MathML\" display=\"block\"><semantics><mrow><msub><mi>p</mi><mi>U</mi></msub><mo>&#x0003D;</mo><mfrac><mrow><mn>!uM!</mn></mrow><mrow><mn>!uN!</mn></mrow></mfrac><mo>&#x02248;</mo><mn>!uRate!</mn><mi>&#x00025;</mi></mrow><annotation encoding=\"application/x-tex\">p_U=\\frac{!uM!}{!uN!}\\approx !uRate!\\%</annotation></semantics></math>"
 ],
 "institute": [
  "p_R=\\frac{!rM!}{!rN!}\\approx !rRate!\\%",
  "<math xmlns=\"http://www.w3.org/1998/Math/MathML\" display=\"block\"><semantics><mrow><msub><mi>p</mi><mi>R</mi></msub><mo>&#x0003D;</mo><mfrac><mrow><mn>!rM!</mn></mrow><mrow><mn>!rN!</mn></mrow></mfrac><mo>&#x02248;</mo><mn>!rRate!</mn><mi>&#x00025;</mi></mrow><annotation encoding=\"application/x-tex\">p_R=\\frac{!rM!}{!rN!}\\approx !rRate!\\%</annotation></semantics></math>"
 ],
 "difference": [
  "\\Delta=100(p_R-p_U)\\approx !gap!\\ \\%\\mathrm{p}",
  "<math xmlns=\"http://www.w3.org/1998/Math/MathML\" display=\"block\"><semantics><mrow><mi>&#x00394;</mi><mo>&#x0003D;</mo><mn>100</mn><mo stretchy=\"false\">&#x00028;</mo><msub><mi>p</mi><mi>R</mi></msub><mo>&#x02212;</mo><msub><mi>p</mi><mi>U</mi></msub><mo stretchy=\"false\">&#x00029;</mo><mo>&#x02248;</mo><mn>!gap!</mn><mtext>&#x000A0;</mtext><mi>&#x00025;</mi><mi>&#x00070;</mi></mrow><annotation encoding=\"application/x-tex\">\\Delta=100(p_R-p_U)\\approx !gap!\\ \\%\\mathrm{p}</annotation></semantics></math>"
 ],
 "exclusive": [
  "p_{g\\setminus C}=\\frac{M_g-M_C}{N_g-N_C}",
  "<math xmlns=\"http://www.w3.org/1998/Math/MathML\" display=\"block\"><semantics><mrow><msub><mi>p</mi><mrow><mi>g</mi><mi>&#x029F5;</mi><mi>C</mi></mrow></msub><mo>&#x0003D;</mo><mfrac><mrow><msub><mi>M</mi><mi>g</mi></msub><mo>&#x02212;</mo><msub><mi>M</mi><mi>C</mi></msub></mrow><mrow><msub><mi>N</mi><mi>g</mi></msub><mo>&#x02212;</mo><msub><mi>N</mi><mi>C</mi></msub></mrow></mfrac></mrow><annotation encoding=\"application/x-tex\">p_{g\\setminus C}=\\frac{M_g-M_C}{N_g-N_C}</annotation></semantics></math>"
 ],
 "pairs": [
  "q_{AB}=\\frac{n_{AB}+n_{BA}}{M}=\\frac{!ab!+!ba!}{!M!}\\approx !pairRate!\\%",
  "<math xmlns=\"http://www.w3.org/1998/Math/MathML\" display=\"block\"><semantics><mrow><msub><mi>q</mi><mrow><mi>A</mi><mi>B</mi></mrow></msub><mo>&#x0003D;</mo><mfrac><mrow><msub><mi>n</mi><mrow><mi>A</mi><mi>B</mi></mrow></msub><mo>&#x0002B;</mo><msub><mi>n</mi><mrow><mi>B</mi><mi>A</mi></mrow></msub></mrow><mrow><mi>M</mi></mrow></mfrac><mo>&#x0003D;</mo><mfrac><mrow><mn>!ab!</mn><mo>&#x0002B;</mo><mn>!ba!</mn></mrow><mrow><mn>!M!</mn></mrow></mfrac><mo>&#x02248;</mo><mn>!pairRate!</mn><mi>&#x00025;</mi></mrow><annotation encoding=\"application/x-tex\">q_{AB}=\\frac{n_{AB}+n_{BA}}{M}=\\frac{!ab!+!ba!}{!M!}\\approx !pairRate!\\%</annotation></semantics></math>"
 ]
};
function renderMath(group){
 const {u,r,gap}=measures(group);
 const values={M:group.m,N:group.n,p:(100*group.m/group.n).toFixed(3),
  uM:u.m,rM:r.m,uN:u.n,rN:r.n,ratio:r.m?(u.m/r.m).toFixed(3):null,
  uRate:u.rate.toFixed(3),rRate:r.rate.toFixed(3),
  gap:gap.toFixed(Math.abs(gap)<.001?5:3)};
 const substitute=text=>text.replace(/!(\w+)!/g,(_,fieldName)=>String(values[fieldName]));
 for(const slot of document.querySelectorAll('[data-formula]')){
   if(slot.dataset.formula==='multiple'&&!r.m){
     slot.dataset.tex='';
     slot.textContent='독립 연구소 후보가 0편이므로 배율을 계산하지 않음.';
     continue;
   }
   const [source,mathml]=notation[slot.dataset.formula];
   slot.dataset.tex=substitute(source);
   slot.innerHTML=substitute(mathml);
 }
}
