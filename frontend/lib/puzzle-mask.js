export function puzzleEdgeClasses(edges = {}) {
  return ["top", "right", "bottom", "left"].map(side => `edge-${side}-${edges[side] ?? "flat"}`).join(" ");
}

const edge = value => value === "tab" || value === "blank" ? value : "flat";

export function puzzleClipPath(edges = {}) {
  const top=edge(edges.top),right=edge(edges.right),bottom=edge(edges.bottom),left=edge(edges.left);
  const topPath=top==="flat"?"L.89 .11":top==="tab"?"L.4 .11 C.42 .11 .44 .1 .42 .08 C.44 0 .56 0 .58 .08 C.56 .1 .58 .11 .6 .11 L.89 .11":"L.4 .11 C.42 .11 .44 .12 .42 .14 C.44 .22 .56 .22 .58 .14 C.56 .12 .58 .11 .6 .11 L.89 .11";
  const rightPath=right==="flat"?"L.89 .89":right==="tab"?"L.89 .4 C.89 .42 .9 .44 .92 .42 C1 .44 1 .56 .92 .58 C.9 .56 .89 .58 .89 .6 L.89 .89":"L.89 .4 C.89 .42 .88 .44 .86 .42 C.78 .44 .78 .56 .86 .58 C.88 .56 .89 .58 .89 .6 L.89 .89";
  const bottomPath=bottom==="flat"?"L.11 .89":bottom==="tab"?"L.6 .89 C.58 .89 .56 .9 .58 .92 C.56 1 .44 1 .42 .92 C.44 .9 .42 .89 .4 .89 L.11 .89":"L.6 .89 C.58 .89 .56 .88 .58 .86 C.56 .78 .44 .78 .42 .86 C.44 .88 .42 .89 .4 .89 L.11 .89";
  const leftPath=left==="flat"?"L.11 .11":left==="tab"?"L.11 .6 C.11 .58 .1 .56 .08 .58 C0 .56 0 .44 .08 .42 C.1 .44 .11 .42 .11 .4 L.11 .11":"L.11 .6 C.11 .58 .12 .56 .14 .58 C.22 .56 .22 .44 .14 .42 C.12 .44 .11 .42 .11 .4 L.11 .11";
  return `M.11 .11 ${topPath} ${rightPath} ${bottomPath} ${leftPath} Z`;
}
