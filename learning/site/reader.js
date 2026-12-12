"use strict";
(() => {
  const t=(a,b)=>document.documentElement.lang==="en"?b:a;
  const article=document.querySelector("article");
  for(const block of article.querySelectorAll("div.sourceCode")){
    const code=block.querySelector("pre code");
    const tools=document.createElement("div");
    tools.className="codebar";
    const label=document.createElement("span");
    label.textContent="Python";
    const button=document.createElement("button");
    button.type="button";
    const message=t("复制代码","Copy code");
    button.textContent=message;
    button.addEventListener("click",async()=>{
      try {
        await navigator.clipboard.writeText(code.textContent);
        button.textContent=t("已复制","Copied");
      } catch {
        const range=document.createRange();
        range.selectNodeContents(code);
        const selection=window.getSelection();
        selection.removeAllRanges();selection.addRange(range);
        button.textContent=t("已选中，请复制","Selected. Copy now");
      }
      setTimeout(()=>{button.textContent=message;},2300);
    });
    tools.append(label,button);
    block.prepend(tools);
  }
  for(const answer of article.querySelectorAll("p>strong:first-child")){
    if(!/^(解答|Answer[.]?)$/.test(answer.textContent.trim()))continue;
    const p=answer.parentElement;
    const wrapper=document.createElement("details"), summary=document.createElement("summary");
    wrapper.className="solution";
    summary.textContent=t("展开解答","Show solution");
    p.before(wrapper);
    wrapper.append(summary,p);
  }
})();
