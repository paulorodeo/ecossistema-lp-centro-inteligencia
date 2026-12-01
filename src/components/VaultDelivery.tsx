const repository = 'https://github.com/paulorodeo/ecossistema-lp-centro-inteligencia';
const deliveryRevision = 'beb2eca6e22bbc97202969a3094c2cb05a9727d3';
const delivery = `${repository}/blob/${deliveryRevision}`;
const format = new Intl.NumberFormat('pt-BR');

const totals = [
  ['Manifestações inventariadas', 14731],
  ['Unidades consolidadas', 11192],
  ['Fichas individuais', 7698],
  ['Notas Markdown', 8651],
  ['Wikilinks conferidos', 78805],
  ['Tamanho do ZIP', '23 MB'],
] as const;

const inventory = [
  ['Publicações WordPress', 6430],
  ['GUIDs distintos de podcasts', 2440],
  ['Feeds RSS', 5],
  ['Episódios LíderCast', 465],
  ['Ocorrências de participantes', 443],
  ['IDs de vídeos referenciados', 4255],
  ['Referências audiovisuais', 5406],
  ['Obras bibliográficas', 10],
  ['ISBNs identificados', 8],
  ['Ofertas comerciais', 27],
  ['Palestras', 18],
  ['Registros Premium', 34],
  ['Tags históricas', 6476],
  ['Relações post-taxonomia', 23594],
] as const;

export function VaultDelivery() {
  return (
    <div className="vault-delivery">
      <section className="panel vault-summary" aria-labelledby="vault-title">
        <header className="panel-heading">
          <div className="eyebrow">Balanço final da Arquitetura Semântica V2</div>
          <h2 id="vault-title">Luciano Pires — Knowledge Vault V2</h2>
          <p className="vault-date">Entrega de <time dateTime="2026-12-01">1º de dezembro de 2026</time></p>
        </header>
        <dl className="vault-totals">
          {totals.map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{typeof value === 'number' ? format.format(value) : value}</dd>
            </div>
          ))}
        </dl>
        <div className="vault-status">
          <span aria-hidden="true">✓</span>
          <div>
            <strong>Testes estruturais aprovados</strong>
            <p>No Obsidian para Linux, 13 de 15 itens foram aprovados. A abertura de uma fonte ficou parcialmente verificada e a medição no Windows/WSL segue pendente.</p>
            <p>Curadoria semântica e permissões de reutilização permanecem pendentes.</p>
          </div>
        </div>
        <div className="vault-actions">
          <a className="button primary" href={`${repository}/raw/${deliveryRevision}/Vault-V2.zip`}>Baixar Vault-V2.zip</a>
          <a className="button" href={`${delivery}/hom/check.md`}>Ver checklist</a>
        </div>
      </section>
      <section className="panel vault-inventory" aria-labelledby="vault-inventory-title">
        <header className="panel-heading">
          <h2 id="vault-inventory-title">Dimensão do patrimônio inventariado</h2>
        </header>
        <dl className="vault-rows">
          {inventory.map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{format.format(value)}</dd>
            </div>
          ))}
        </dl>
        <p className="vault-note">As contagens medem dimensões diferentes do acervo. Os 34 registros Premium incluem 32 cartões da vitrine e duas referências do menu de Cursos.</p>
        <a className="text-button vault-source" href={`${delivery}/Fontes%20p%C3%BAblicas/Checkpoints%20-%20Lote%20009.json`}>Consultar checkpoint do Lote 009</a>
      </section>
    </div>
  );
}
