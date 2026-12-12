"use strict";
(() => {
  const container = document.getElementById("files");
  const search = document.getElementById("search");
  const count = document.getElementById("count");
  const t = (zh, en) => document.documentElement.lang === "en" ? en : zh;
  const url = container.dataset.url;
  let files;

  function file(path, label) {
    const a = document.createElement("a");
    a.textContent = label;
    a.href = url + path.split("/").map(encodeURIComponent).join("/");
    a.title = path;
    return a;
  }

  function nodes(paths, prefix) {
    const branches = new Map();
    const leaves = [];
    const group = document.createDocumentFragment();
    for (const path of paths) {
      const name = path.slice(prefix.length).split("/")[0];
      if (path===prefix+name) {
        leaves.push(file(path,name));
      } else {
        if (!branches.has(name)) branches.set(name,[]);
        branches.get(name).push(path);
      }
    }
    for (const [name, children] of branches) {
      const branch = document.createElement("details");
      const title = document.createElement("summary");
      title.textContent = name + "/  ("+children.length+")";
      branch.append(title);
      branch.ontoggle = () => {
        if (branch.open && branch.childElementCount===1)
          branch.append(nodes(children,prefix+name+"/"));
      };
      group.append(branch);
    }
    group.append(...leaves);
    return group;
  }

  function display() {
    if (!files) return;
    const query = search.value.trim().toLowerCase();
    const matches = query ? files.filter(f=>f.toLowerCase().includes(query)) : files;
    count.textContent = matches.length + t(" 个文件"," files");
    container.replaceChildren();
    container.scrollTop = 0;
    if (!query) {
      container.append(nodes(files,""));
      return;
    }
    if (!matches.length) container.textContent = t("没有匹配路径，请尝试文件名的一部分。","No matches. Try part of a file name.");
    let cursor = 0;
    const more = document.createElement("button");
    more.textContent = t("显示更多","Show more");
    more.onclick = () => {
      more.remove();
      const page = matches.slice(cursor,cursor+80);
      container.append(...page.map(path=>file(path,path)));
      cursor += page.length;
      if (cursor<matches.length) container.append(more);
    };
    more.onclick();
  }
  function load() {
    count.textContent=t("正在加载…","Loading…");
    fetch("files.json").then(r=>{
      if (!r.ok) throw new Error(String(r.status));
      return r.json();
    }).then(list=>{
      files=list;
      display();
    }).catch(()=>{
      count.textContent=t("暂时无法加载索引","Index unavailable");
    });
  }
  search.addEventListener("input",display);
  for (const b of document.querySelectorAll("[data-path]")) b.onclick=()=>{
    search.value=b.dataset.path; display();
  };
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(([entry])=>{
      if (entry.isIntersecting) {observer.disconnect(); load();}
    },{rootMargin:"600px"});
    observer.observe(container);
  } else load();
})();
