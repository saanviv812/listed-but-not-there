const icons = import.meta.glob<string>("./icons/*.svg", { eager: true, query: "?url", import: "default" });
export const Icon = ({ name }: { name: string }) => <span className="icon" aria-hidden="true" style={{ "--i": `url("${icons[`./icons/${name}.svg`]}")` } as React.CSSProperties} />;
