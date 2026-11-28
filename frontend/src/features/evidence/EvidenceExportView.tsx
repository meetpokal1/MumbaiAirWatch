import React, { useState } from 'react'
import type { EpisodeDetail } from '@/types'
import {
  FileText,
  Download,
  Copy,
  Check,
  Code2,
  FileCheck2,
} from 'lucide-react'

interface EvidenceExportViewProps {
  detail: EpisodeDetail
}

export const EvidenceExportView: React.FC<EvidenceExportViewProps> = ({ detail }) => {
  const [viewFormat, setViewFormat] = useState<'markdown' | 'json'>('markdown')
  const [copied, setCopied] = useState<boolean>(false)

  const markdownContent = detail.canonical_dossier_markdown
  const jsonContent = JSON.stringify(detail, null, 2)

  const activeContent = viewFormat === 'markdown' ? markdownContent : jsonContent

  const handleCopy = () => {
    navigator.clipboard.writeText(activeContent).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }

  const handleDownload = (format: 'markdown' | 'json') => {
    const isMd = format === 'markdown'
    const blob = new Blob([isMd ? markdownContent : jsonContent], {
      type: isMd ? 'text/markdown;charset=utf-8;' : 'application/json;charset=utf-8;',
    })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = isMd
      ? `mumbai_airwatch_dossier_${detail.episode_id}.md`
      : `mumbai_airwatch_evidence_${detail.episode_id}.json`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-6">
      {/* Header & Canonical Parity Notice */}
      <div className="p-4 rounded-xl border border-slate-200 bg-white shadow-xs space-y-2">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <div>
            <div className="flex items-center gap-2 text-slate-900 font-semibold text-sm">
              <FileCheck2 className="w-4 h-4 text-teal-600" />
              <span>Area E — Canonical Evidence Dossier & Audit Export</span>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Authoritative, pre-compiled dossier generated directly by the Python analytical engine.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleCopy}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 transition-colors shadow-2xs"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
              <span>{copied ? 'Copied to Clipboard' : 'Copy Text'}</span>
            </button>

            <button
              onClick={() => handleDownload('markdown')}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-teal-700 text-white hover:bg-teal-800 transition-colors shadow-xs"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Download Markdown</span>
            </button>

            <button
              onClick={() => handleDownload('json')}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium border border-teal-300 bg-teal-50 text-teal-800 hover:bg-teal-100 transition-colors shadow-2xs"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Download JSON</span>
            </button>
          </div>
        </div>

        {/* View Format Selector */}
        <div className="flex items-center gap-2 pt-2 border-t border-slate-100 text-xs">
          <span className="text-slate-400 font-medium">Format:</span>
          <button
            onClick={() => setViewFormat('markdown')}
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md transition-colors ${
              viewFormat === 'markdown'
                ? 'bg-slate-800 text-white font-semibold'
                : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            <FileText className="w-3.5 h-3.5" />
            <span>Canonical Markdown Dossier</span>
          </button>

          <button
            onClick={() => setViewFormat('json')}
            className={`flex items-center gap-1.5 px-2.5 py-1 rounded-md transition-colors ${
              viewFormat === 'json'
                ? 'bg-slate-800 text-white font-semibold'
                : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            <Code2 className="w-3.5 h-3.5" />
            <span>Partitioned JSON Asset</span>
          </button>
        </div>
      </div>

      {/* Dossier Content Preview */}
      <div className="p-5 rounded-xl border border-slate-200 bg-white shadow-xs font-mono text-xs overflow-x-auto max-h-[600px] overflow-y-auto">
        <pre className="text-slate-800 whitespace-pre-wrap leading-relaxed select-text font-mono text-[12px]">
          {activeContent}
        </pre>
      </div>
    </div>
  )
}
