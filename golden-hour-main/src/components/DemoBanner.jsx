import React from 'react';
import { AlertTriangle, Cloud, Cpu, Database } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function DemoBanner() {
  const { health, isCloudMode } = useAuth();
  const storage = health?.storage_backend || (isCloudMode ? 'AWS_DYNAMODB' : 'SQLITE_FALLBACK');
  const isLocalStack = Boolean(health?.localstack_endpoint_url);
  const isDynamoLocal = storage === 'DYNAMODB_LOCAL';

  return (
    <div
      className={`px-4 py-2 text-xs font-medium flex flex-wrap items-center justify-between gap-2 ${
        isDynamoLocal
          ? 'bg-indigo-50 border-b border-indigo-200 text-indigo-950'
          : isCloudMode
          ? 'bg-sky-950 border-b border-sky-800 text-sky-100'
          : 'bg-amber-50 border-b border-amber-200 text-amber-900'
      }`}
    >
      <div className="flex items-center gap-2">
        {isDynamoLocal ? <Database className="w-4 h-4 text-indigo-700" /> : isCloudMode ? <Cloud className="w-4 h-4 text-sky-300" /> : <Cpu className="w-4 h-4 text-amber-600" />}
        <span className="font-bold uppercase tracking-wide">
          {isLocalStack
            ? `LOCAL AWS TOOLS: LocalStack (${health?.localstack_endpoint_url}) + Cedar`
            : isDynamoLocal
            ? `LOCAL AWS TOOLS: DynamoDB Local (${health?.dynamodb_endpoint_url || 'localhost:8001'}) + Cedar`
            : isCloudMode
            ? 'CLOUD MODE (AWS Serverless)'
            : 'LOCAL DEMO MODE (Shared SQLite)'}
        </span>
        <span className="hidden sm:inline opacity-85">
          | Website 1: Golden Hour Main Platform (Patient, Paramedic, Dispatcher &amp; Family) — Simulated hospitals &amp; ambulances.
        </span>
      </div>
      <div className="flex items-center gap-1.5 text-[11px]">
        <AlertTriangle className="w-3.5 h-3.5" />
        <span>Hackathon prototype — NOT certified EMS</span>
      </div>
    </div>
  );
}
