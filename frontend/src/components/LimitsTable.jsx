import { useId } from 'react';

export function LimitsTable({ t }) {
  const captionId = useId();

  const rows = [
    {
      name: t.microName,
      investment: t.microInvestment,
      turnover: t.microTurnover,
    },
    {
      name: t.smallName,
      investment: t.smallInvestment,
      turnover: t.smallTurnover,
    },
    {
      name: t.mediumName,
      investment: t.mediumInvestment,
      turnover: t.mediumTurnover,
    },
  ];

  return (
    <div
      tabIndex={0}
      role="region"
      aria-labelledby={captionId}
      className="table-wrapper"
    >
      <table className="limits-table">
        <caption id={captionId}>{t.tableCaption}</caption>
        <thead>
          <tr>
            <th scope="col">{t.colCategory}</th>
            <th scope="col">{t.colInvestment}</th>
            <th scope="col">{t.colTurnover}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.name}>
              <th scope="row">{row.name}</th>
              <td data-label={t.colInvestment}>{row.investment}</td>
              <td data-label={t.colTurnover}>{row.turnover}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
