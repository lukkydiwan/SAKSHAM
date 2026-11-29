import { FormEvent, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';

export default function Home() {
  const navigate = useNavigate();
  const draft = useLocation().state?.draft ?? {};
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    const list = (key: string) => String(fields[key]).split(',').map(s => s.trim()).filter(Boolean);
    const profile = { ...fields, skills: list('skills'), roles: list('roles'),
      require_roles: !!fields.require_roles, require_location: !!fields.require_location,
      require_mode: !!fields.require_mode };
    setBusy(true);
    setError('');
    try {
      const response = await fetch('/api/recommendations', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(profile)
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.error || 'Search is unavailable. Please try again.');
      }
      navigate('/results', { state: { ...await response.json(), draft: fields } });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Search failed. Please try again.');
    } finally { setBusy(false); }
  }
  const required = (key: string, label: string) => <label className="choice">
    <input type="checkbox" name={'require_' + key} defaultChecked={!!draft['require_' + key]} /> Require {label}
  </label>;
  return <main className="search-shell">
    <header><p className="brand">SAKSHAM</p><h1>Find an internship</h1>
      <p>Explore a demo catalog using your experience and preferences.</p></header>
    <form onSubmit={search} className="search-panel">
      <fieldset><legend>Your background</legend>
        <label>Education<select name="education" defaultValue={draft.education || ''} required>
          <option value="">Select level</option>{['10th','12th','diploma','bachelor','master'].map(x => <option key={x}>{x}</option>)}
        </select></label>
        <label>Skills (comma-separated)<input name="skills" defaultValue={draft.skills} placeholder="Python, SQL" required /></label>
        <label>Projects<textarea name="projects" maxLength={3000} defaultValue={draft.projects} placeholder="What have you built?" /></label>
        <label>Profile summary<textarea name="summary" maxLength={3000} defaultValue={draft.summary} /></label>
      </fieldset>
      <fieldset><legend>Your preferences</legend>
        <label>Target roles (comma-separated)<input name="roles" required defaultValue={draft.roles} placeholder="Backend, software engineering" /></label>
        {required('roles','one of these roles')}
        <label>Location<input name="location" defaultValue={draft.location} placeholder="Shillong" /></label>
        {required('location','this location')}
        <label>Work mode<select name="mode" defaultValue={draft.mode || ''}><option value="">Any mode</option>
          {['remote','hybrid','on-site'].map(x => <option key={x}>{x}</option>)}</select></label>
        {required('mode','this work mode')}
      </fieldset>
      {error && <p role="alert">{error}</p>}
      <Button disabled={busy}>{busy ? 'Finding internships…' : 'Find internships'}</Button>
    </form>
  </main>;
}
