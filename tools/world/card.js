// Make a local preview using fixed labels and verdicts only. No user text, URL or model metadata.
const ResultCard=(()=>{
  const ink="#0e3036", mint="#71e6b5", pale="#c3deda", salmon="#ffb28e";
  const permitted=["correct","incorrect","wrongRow","invalid_format","empty","wrong_id"];

  function card(code,score) {
    const words=WebData.labels[code], labels=UI[code], lang=WorldData.catalog[code];
    const rtl=lang.dir==="rtl", quiz=Array.isArray(score);
    if (quiz ? score.length!==3||!score.every(v=>typeof v==="boolean") : !permitted.includes(score))
      throw new TypeError("Unexpected card result");
    const canvas=el("canvas","card-art");
    canvas.width=1200; canvas.height=630;
    const c=canvas.getContext("2d");
    const font=getComputedStyle(root).fontFamily;
    const heading=quiz?labels.practice:words.single;
    const status=quiz?labels.score:score==="wrongRow"?words.wrongRow:labels[score];
    const total=quiz?count(score.filter(Boolean).length)+" / "+count(score.length):"";
    canvas.setAttribute("role","img");
    canvas.setAttribute("aria-label",["Veritas Table Bench",heading,status,total].filter(Boolean).join(" · "));
    function box(x,y,w,h,r,color) {
      c.beginPath();
      if (c.roundRect) c.roundRect(x,y,w,h,r);
      else c.rect(x,y,w,h);
      c.fillStyle=color; c.fill();
    }
    function circle(x,y,r,color) {
      c.beginPath(); c.arc(x,y,r,0,Math.PI*2); c.fillStyle=color; c.fill();
    }
    function markResult(x,y,size,ok) {
      c.save(); c.translate(x,y); c.scale(size,size);
      c.strokeStyle=ink; c.lineWidth=.21; c.lineCap=c.lineJoin="round";
      c.beginPath();
      if (ok) { c.moveTo(-.56,0); c.lineTo(-.15,.42); c.lineTo(.59,-.39); }
      else { c.moveTo(-.39,-.39); c.lineTo(.39,.39); c.moveTo(-.39,.39); c.lineTo(.39,-.39); }
      c.stroke(); c.restore();
    }
    function text(value,x,y,size,weight,color,width,align="left",direction="ltr",family=font) {
      c.direction=direction; c.textAlign=align; c.textBaseline="middle";
      c.fillStyle=color; c.font=weight+" "+size+"px "+family;
      c.fillText(value,x,y,width);
    }
    const start=rtl?1134:66, align=rtl?"right":"left";
    // The title and address have a fixed reading direction, even on an RTL card.
    box(0,0,1200,630,0,ink);
    box(65,49,61,61,15,mint);
    for (let i=0;i<3;i++) box(80,65+i*12,i===1?20:31,6,3,ink);
    text("Veritas Table Bench",144,82,35,670,"white",592,"left","ltr","system-ui,sans-serif");
    text(lang.name,1134,82,30,550,pale,354,"right",lang.dir);
    box(66,149,1068,2,1,"#33545a");
    box(66,494,1068,2,1,"#33545a");
    const path="tomasek98765-sys.github.io/veritas-table-bench/";
    text(path+(quiz?"":"?try=1")+"#"+code,66,562,28,500,pale,1000,"left","ltr","system-ui,sans-serif");
    c.beginPath(); c.moveTo(1103,573); c.lineTo(1129,547); c.lineTo(1107,547);
    c.moveTo(1129,547); c.lineTo(1129,569);
    c.strokeStyle=mint; c.lineWidth=4; c.lineCap="round"; c.stroke();
    text(heading,start,214,34,620,mint,615,align,lang.dir);
    if (quiz) {
      text(total,start,326,126,750,"white",600,align,"ltr","system-ui,sans-serif");
      text(status,start,429,35,560,pale,624,align,lang.dir);
      const left=rtl?68:738;
      score.forEach((passed,i)=>{
        const y=188+94*i, color=passed?mint:salmon;
        box(left,y,396,76,15,"#1b4348");
        text(count(i+1),left+40,y+39,30,670,"white",46,"center");
        box(left+77,y+33,101,10,5,"#84a8a7");
        box(left+200,y+33,67,10,5,"#577f80");
        circle(left+350,y+38,23,color); markResult(left+350,y+38,19,passed);
      });
    } else {
      const positive=score==="correct", color=positive?mint:salmon;
      let size=66, lines;
      do {
        c.font="700 "+size+"px "+font;
        const tight=code==="zh"||code==="ja";
        const tokens=tight?Array.from(status):status.split(" ");
        lines=[""];
        for (const token of tokens) {
          const last=lines.at(-1), next=last+(last&&!tight?" ":"")+token;
          if (last&&c.measureText(next).width>665) lines.push(token);
          else lines[lines.length-1]=next;
        }
        if (lines.length<=2) break;
        size-=2;
      } while (size>=36);
      lines.forEach((line,i)=>text(line,start,351+(i-(lines.length-1)/2)*size*1.52,size,700,
                                   "white",665,align,lang.dir));
      const x=rtl?223:977;
      circle(x,323,132,"#1a454a"); circle(x,323,109,"#29575b");
      circle(x,323,83,color); markResult(x,323,71,positive);
    }
    return canvas;
  }

  function show(score) {
    const code=S.ui, words=WebData.labels[code];
    const name="Veritas-"+(Array.isArray(score)?"quiz":"reply")+"-"+code+".png";
    const canvas=card(code,score);
    const title=tag(el("h2","",words.card),"card-title");
    const hint=tag(el("p","help",words.hint),"card-hint");
    const close=button(words.close,"card-close",()=>dlg.close(),"ghost");
    const controls=group(close);
    const dlg=tag(el("dialog","card-dialog",title,canvas,hint,controls),"card-preview");
    dlg.setAttribute("aria-labelledby","card-title");
    dlg.setAttribute("aria-describedby","card-hint");
    dlg.addEventListener("close",()=>dlg.remove(),{once:true});
    document.body.append(dlg); dlg.showModal();
    canvas.toBlob(blob=>{
      if (!dlg.open) return;
      if (!blob) { hint.textContent=t.generic; return; }
      controls.append(button(words.png,"card-save",()=>download(name,blob,"image/png"),"solid","down"));
      // Only offer the native sheet when this device supports sharing a PNG file.
      if (!navigator.share||!navigator.canShare||typeof File!=="function") return;
      const payload={files:[new File([blob],name,{type:"image/png"})]};
      try { if (!navigator.canShare(payload)) return; }
      catch { return; }
      controls.append(button(words.sendCard,"card-send",async()=>{
        try { await navigator.share(payload); }
        catch (e) { if (e.name!=="AbortError") hint.textContent=t.generic+" · "+words.png; }
      },"outline","up"));
    },"image/png");
  }
  return {show};
})();
