import { Earths } from "./Earths";
import { TryIt } from "./TryIt";

export function App() {
  return (
    <main>
      <header className="dark">
        <h1>Listed but not there</h1>
        <p className="lead">NASA lists two versions of the same plant greenness data. Only one of them has files. I built a search that checks this before it suggests a dataset.</p>
        <Earths />
      </header>
      <section className="light">
        <h2>Try it</h2>
        <p className="lead">Ask for data in your own words. The search looks through 8,058 NASA datasets, then asks NASA if the files are there.</p>
        <TryIt />
      </section>
    </main>
  );
}
