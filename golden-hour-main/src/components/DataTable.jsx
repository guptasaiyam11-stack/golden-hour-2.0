import React from 'react';

export default function DataTable({ columns, rows, emptyMessage = 'No records available.' }) {
  if (!rows || rows.length === 0) {
    return <div className="gh-panel p-8 text-center text-sm text-slate-500">{emptyMessage}</div>;
  }
  return (
    <div className="gh-panel overflow-hidden">
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50">
            <tr>
              {columns.map((col) => (
                <th key={col.key} className="px-4 py-3 text-left text-xs font-bold uppercase tracking-wider text-slate-600">{col.header}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 bg-white">
            {rows.map((row, idx) => (
              <tr key={row.id || row.referral_id || row.hospital_id || row.emergency_id || idx} className="hover:bg-slate-50">
                {columns.map((col) => (
                  <td key={col.key} className="px-4 py-3 align-top text-slate-800">{col.render ? col.render(row) : row[col.key]}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
