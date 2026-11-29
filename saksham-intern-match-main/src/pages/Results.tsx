import { Navigate, useLocation, Link } from 'react-router-dom';

type Listing = {
  id: number; title: string; company: string | null; location: string; mode: string;
  status: string; description: string; source: string; source_url: string | null;
  application_url: string | null; matched_skills: string[]; missing_skills: string[]; explanation: string;
};

export default function Results() {
  const { state } = useLocation();
  if (!state?.internships) return <Navigate to="/" replace />;
  return <main className="search-shell">
    <header><p className="brand">SAKSHAM</p><h1>Internship matches</h1>
      <p>{state.internships.length} of {state.eligible_count} eligible listings shown</p>
      <Link to="/" state={{ draft: state.draft }}>Edit your profile</Link>
    </header>
    {state.internships.length === 0 && <section className="search-panel"><h2>No eligible listings</h2>
      <p>Review your education level and required preferences in your profile.</p></section>}
    {state.internships.map((item: Listing) => <article key={item.id} className="search-panel">
      <p className="brand">{item.status} listing</p><h2>{item.title}</h2>
      <p>{item.company || 'Company unspecified'} · {item.location} · {item.mode}</p>
      <p>{item.description}</p><p>{item.explanation}</p>
      <p><strong>Matched skills</strong> {item.matched_skills.join(', ') || 'None identified'}</p>
      <p><strong>Requirements without profile evidence</strong> {item.missing_skills.join(', ') || 'None'}</p>
      <p>{item.source_url ? <a href={item.source_url}>{item.source}</a> : item.source}</p>
      {item.status === 'active' && item.application_url ? <a href={item.application_url}>Apply for this internship</a> : <small>Applications unavailable</small>}
    </article>)}
  </main>;
}
