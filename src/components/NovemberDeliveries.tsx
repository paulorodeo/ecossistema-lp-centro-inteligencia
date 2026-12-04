import type { NovemberDelivery } from '../core/november-deliveries';

const stages = {
  decision: 'Decisão',
  document: 'Documento',
  code: 'Código',
  tests: 'Testes',
  deployment: 'Deploy',
  acceptance: 'Aceite',
} as const;

export function NovemberDeliveries({ items }: { items: NovemberDelivery[] }) {
  return <section className="panel november-deliveries" aria-labelledby="november-title">
    <h2 id="november-title">Entregas de novembro de 2026</h2>
    <p className="section-description">Inventário do fechamento. Os indicadores do painel usam os registros persistentes por módulo.</p>
    {items.map(item => <details key={item.id}>
      <summary>{item.title}</summary>
      <dl>{(Object.keys(stages) as (keyof typeof stages)[]).map(stage =>
        <div key={stage}><dt>{stages[stage]}</dt><dd>{item.stages[stage] ?? 'Não verificado'}</dd></div>
      )}</dl>
      {item.links?.map(link => <a key={link.url} href={link.url}>{link.label} ↗</a>)}
      {item.documents && <ul>{item.documents.map(doc => <li key={doc.id}>
        <strong>{doc.title}</strong><br/><small>{doc.relativePath} · SHA-256 {doc.sha256}</small>
      </li>)}</ul>}
    </details>)}
  </section>;
}
