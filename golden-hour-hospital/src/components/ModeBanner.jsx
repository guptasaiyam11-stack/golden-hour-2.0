import React from 'react';
import { Cloud, Cpu, Database, ShieldCheck } from 'lucide-react';
import { useHospitalAuth } from '../context/HospitalAuthContext';

export default function ModeBanner() {
  const { health, isCloudMode } = useHospitalAuth();
  const storage = health?.storage_backend || (isCloudMode ? 'AWS_DYNAMODB' : 'SQLITE_FALLBACK');
  const isLocalStack = Boolean(health?.localstack_endpoint_url);
  const isDynamoLocal = storage === 'DYNAMODB_LOCAL';

  return (
    <div
      className={`px-4 py-2 text-xs font-medium flex flex-wrap items-center justify-between gap-2 ${
        isDynamoLocal
          ? 'bg-indigo-50 border-b border-indigo-200 text-indigo-950'
          : isCloudMode
          ? 'bg-clinical-950 border-b border-clinical-800 text-teal-100'
          : 'bg-amber-50 border-b border-amber-200 text-amber-900'
      }`}
    >
      <div className="flex items-center gap-2">
        {isDynamoLocal ? <Database className="w-4 h-4 text-indigo-700" /> : isCloudMode ? <Cloud className="w-4 h-4 text-teal-300" /> : <Cpu className="w-4 h-4 text-amber-600" />}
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
          | Website 2: Golden Hour Hospital Portal — Hospital-isolated referral, ambulance &amp; handover desk.
        </span>
      </div>
      <span className="flex items-center gap-1 text-[11px]">
        <ShieldCheck className="w-3.5 h-3.5" /> Server-enforced hospital isolation active
      </span>
    </div>
  );
}
