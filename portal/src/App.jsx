import { useState, useEffect } from 'react'
import './index.css'
import AddJobModal from './components/AddJobModal'
import { DiscoveryControls, DiscoveryStats, DiscoveredJobsList } from './components/DiscoveryComponents'
import AISettingsPanel from './components/AISettingsPanel'

// FitScoreRing — SVG ring showing fit score (48px default)
function FitScoreRing({ score, size = 48 }) {
    const r = (size - 6) / 2
    const circ = 2 * Math.PI * r
    const fill = circ - (circ * score) / 100
    const color = score >= 80 ? '#16a34a' : score >= 60 ? '#6366f1' : '#f59e0b'
    return (
        <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
            <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#e5e7eb" strokeWidth={5} />
            <circle
                cx={size / 2} cy={size / 2} r={r} fill="none"
                stroke={color} strokeWidth={5}
                strokeDasharray={circ} strokeDashoffset={fill}
                strokeLinecap="round"
            />
            <text
                x={size / 2} y={size / 2 + 1}
                textAnchor="middle" dominantBaseline="middle"
                style={{ transform: 'rotate(90deg)', transformOrigin: `${size / 2}px ${size / 2}px`, fontSize: '11px', fontWeight: 700, fill: color }}
            >
                {score}%
            </text>
        </svg>
    )
}

// API base URL
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

// InterestedWorkflow component - handles "Interested/Skip" workflow for new listings
function InterestedWorkflow({ job, onUpdate }) {
    const [showSkipReasons, setShowSkipReasons] = useState(false)
    const [skipReasons, setSkipReasons] = useState([])
    const [selectedReasons, setSelectedReasons] = useState([])
    const [newReason, setNewReason] = useState('')
    const [updating, setUpdating] = useState(false)

    useEffect(() => {
        fetchSkipReasons()
    }, [])

    const fetchSkipReasons = async () => {
        try {
            const response = await fetch(`${API_URL}/skip-reasons`)
            const data = await response.json()
            setSkipReasons(data)
        } catch (error) {
            console.error('Error fetching skip reasons:', error)
        }
    }

    const handleInterested = async () => {
        setUpdating(true)
        try {
            const response = await fetch(`${API_URL}/jobs/${job.id}`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    status: 'interested',
                    interested: true
                })
            })
            if (response.ok) {
                onUpdate()
            }
        } catch (error) {
            console.error('Error marking as interested:', error)
        }
        setUpdating(false)
    }

    const handleSkipClick = () => {
        setShowSkipReasons(true)
    }

    const toggleReason = (reasonId) => {
        setSelectedReasons(prev =>
            prev.includes(reasonId)
                ? prev.filter(id => id !== reasonId)
                : [...prev, reasonId]
        )
    }

    const handleAddCustomReason = async () => {
        if (!newReason.trim()) return

        try {
            const response = await fetch(`${API_URL}/skip-reasons`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ reason_text: newReason.trim() })
            })

            if (response.ok) {
                const data = await response.json()
                await fetchSkipReasons()
                setSelectedReasons([...selectedReasons, data.id])
                setNewReason('')
            }
        } catch (error) {
            console.error('Error adding custom reason:', error)
        }
    }

    const handleSkipSubmit = async () => {
        if (selectedReasons.length === 0) {
            alert('Please select at least one reason')
            return
        }

        setUpdating(true)
        try {
            const response = await fetch(`${API_URL}/jobs/${job.id}/skip`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(selectedReasons)
            })

            if (response.ok) {
                onUpdate()
            }
        } catch (error) {
            console.error('Error skipping job:', error)
        }
        setUpdating(false)
    }

    // Don't show if already processed
    if (job.status !== 'new_listing') {
        return null
    }

    return (
        <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-4 rounded border border-blue-200">
            <h4 className="font-semibold text-blue-900 mb-3">Are you interested in this job?</h4>

            {!showSkipReasons ? (
                <div className="flex gap-3">
                    <button
                        onClick={handleInterested}
                        disabled={updating}
                        className="px-6 py-2 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 transition-colors disabled:opacity-50 flex items-center gap-2"
                    >
                        <span>✓</span> Interested
                    </button>
                    <button
                        onClick={handleSkipClick}
                        disabled={updating}
                        className="px-6 py-2 bg-gray-600 text-white rounded-lg font-medium hover:bg-gray-700 transition-colors disabled:opacity-50 flex items-center gap-2"
                    >
                        <span>✗</span> Skip
                    </button>
                </div>
            ) : (
                <div className="space-y-3">
                    <p className="text-sm text-gray-700">Select reason(s) for skipping:</p>

                    <div className="flex flex-wrap gap-2">
                        {skipReasons.map(reason => (
                            <button
                                key={reason.id}
                                onClick={() => toggleReason(reason.id)}
                                className={`px-3 py-1.5 rounded-full text-sm font-medium transition-colors ${selectedReasons.includes(reason.id)
                                    ? 'bg-blue-600 text-white'
                                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                                    }`}
                            >
                                {reason.reason_text}
                            </button>
                        ))}
                    </div>

                    <div className="flex gap-2">
                        <input
                            type="text"
                            value={newReason}
                            onChange={(e) => setNewReason(e.target.value)}
                            placeholder="Add custom reason..."
                            className="flex-1 px-3 py-2 border border-gray-300 rounded text-sm"
                            onKeyPress={(e) => e.key === 'Enter' && handleAddCustomReason()}
                        />
                        <button
                            onClick={handleAddCustomReason}
                            className="px-4 py-2 bg-blue-600 text-white rounded text-sm hover:bg-blue-700"
                        >
                            + Add
                        </button>
                    </div>

                    <div className="flex gap-2 pt-2">
                        <button
                            onClick={handleSkipSubmit}
                            disabled={updating || selectedReasons.length === 0}
                            className="px-4 py-2 bg-red-600 text-white rounded font-medium hover:bg-red-700 transition-colors disabled:opacity-50"
                        >
                            Confirm Skip
                        </button>
                        <button
                            onClick={() => setShowSkipReasons(false)}
                            className="px-4 py-2 bg-gray-300 text-gray-700 rounded font-medium hover:bg-gray-400 transition-colors"
                        >
                            Cancel
                        </button>
                    </div>
                </div>
            )}
        </div>
    )
}

// ApplicationWorkflow component - handles workflow for jobs in Applications tab
function ApplicationWorkflow({ job, onUpdate }) {
    const [updating, setUpdating] = useState(false)

    const updateStatus = async (newStatus) => {
        setUpdating(true)
        try {
            const response = await fetch(`${API_URL}/jobs/${job.id}`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ status: newStatus })
            })
            if (response.ok) {
                onUpdate()
            }
        } catch (error) {
            console.error('Error updating status:', error)
        }
        setUpdating(false)
    }

    if (job.status === 'ready_to_apply') {
        return (
            <div className="bg-gradient-to-r from-green-50 to-emerald-50 p-4 rounded border border-green-200">
                <h4 className="font-semibold text-green-900 mb-3">Application Status: Ready to Apply</h4>
                <div className="flex gap-3">
                    <button
                        onClick={() => updateStatus('applied')}
                        disabled={updating}
                        className="px-4 py-2 bg-green-600 text-white rounded font-medium hover:bg-green-700 transition-colors disabled:opacity-50"
                    >
                        ✓ Mark as Applied
                    </button>
                </div>
            </div>
        )
    }

    if (job.status === 'applied') {
        return (
            <div className="bg-gradient-to-r from-blue-50 to-indigo-50 p-4 rounded border border-blue-200">
                <h4 className="font-semibold text-blue-900 mb-3">Did you get a response?</h4>
                <div className="flex gap-3">
                    <button
                        onClick={() => updateStatus('interview_phone_screen')}
                        disabled={updating}
                        className="px-4 py-2 bg-green-600 text-white rounded font-medium hover:bg-green-700 transition-colors disabled:opacity-50"
                    >
                        📅 Interview Invited
                    </button>
                    <button
                        onClick={() => updateStatus('responded_rejected')}
                        disabled={updating}
                        className="px-4 py-2 bg-red-600 text-white rounded font-medium hover:bg-red-700 transition-colors disabled:opacity-50"
                    >
                        ❌ Rejected
                    </button>
                    <button
                        onClick={() => updateStatus('not_responded')}
                        disabled={updating}
                        className="px-4 py-2 bg-gray-600 text-white rounded font-medium hover:bg-gray-700 transition-colors disabled:opacity-50"
                    >
                        ⏳ No Response Yet
                    </button>
                </div>
            </div>
        )
    }

    if (job.status === 'interview_phone_screen') {
        return (
            <div className="bg-gradient-to-r from-purple-50 to-pink-50 p-4 rounded border border-purple-200">
                <h4 className="font-semibold text-purple-900 mb-3">Phone Screen Outcome?</h4>
                <div className="flex gap-3">
                    <button
                        onClick={() => updateStatus('interview_technical')}
                        disabled={updating}
                        className="px-4 py-2 bg-green-600 text-white rounded font-medium hover:bg-green-700 transition-colors disabled:opacity-50"
                    >
                        ✓ Passed → Technical
                    </button>
                    <button
                        onClick={() => updateStatus('interview_rejected')}
                        disabled={updating}
                        className="px-4 py-2 bg-red-600 text-white rounded font-medium hover:bg-red-700 transition-colors disabled:opacity-50"
                    >
                        ❌ Rejected
                    </button>
                </div>
            </div>
        )
    }

    if (job.status === 'interview_technical') {
        return (
            <div className="bg-gradient-to-r from-purple-50 to-pink-50 p-4 rounded border border-purple-200">
                <h4 className="font-semibold text-purple-900 mb-3">Technical Interview Outcome?</h4>
                <div className="flex gap-3">
                    <button
                        onClick={() => updateStatus('interview_onsite')}
                        disabled={updating}
                        className="px-4 py-2 bg-green-600 text-white rounded font-medium hover:bg-green-700 transition-colors disabled:opacity-50"
                    >
                        ✓ Passed → Onsite
                    </button>
                    <button
                        onClick={() => updateStatus('interview_rejected')}
                        disabled={updating}
                        className="px-4 py-2 bg-red-600 text-white rounded font-medium hover:bg-red-700 transition-colors disabled:opacity-50"
                    >
                        ❌ Rejected
                    </button>
                </div>
            </div>
        )
    }

    if (job.status === 'interview_onsite') {
        return (
            <div className="bg-gradient-to-r from-purple-50 to-pink-50 p-4 rounded border border-purple-200">
                <h4 className="font-semibold text-purple-900 mb-3">Onsite Interview Outcome?</h4>
                <div className="flex gap-3">
                    <button
                        onClick={() => updateStatus('offer')}
                        disabled={updating}
                        className="px-4 py-2 bg-green-600 text-white rounded font-medium hover:bg-green-700 transition-colors disabled:opacity-50"
                    >
                        🎉 Got Offer!
                    </button>
                    <button
                        onClick={() => updateStatus('interview_rejected')}
                        disabled={updating}
                        className="px-4 py-2 bg-red-600 text-white rounded font-medium hover:bg-red-700 transition-colors disabled:opacity-50"
                    >
                        ❌ Rejected
                    </button>
                </div>
            </div>
        )
    }

    return null
}

// UnskipButton component - for skipped jobs
function UnskipButton({ job, onUpdate }) {
    const [updating, setUpdating] = useState(false)

    const handleUnskip = async () => {
        setUpdating(true)
        try {
            const response = await fetch(`${API_URL}/jobs/${job.id}/unskip`, {
                method: 'POST'
            })
            if (response.ok) {
                onUpdate()
            }
        } catch (error) {
            console.error('Error unskipping job:', error)
        }
        setUpdating(false)
    }

    return (
        <button
            onClick={handleUnskip}
            disabled={updating}
            className="px-4 py-2 bg-blue-600 text-white rounded font-medium hover:bg-blue-700 transition-colors disabled:opacity-50 text-sm"
        >
            🔄 Unskip
        </button>
    )
}

// EditReparseDelete component — only visible for pre-applied jobs
function EditReparseDelete({ job, onEdit, onRefresh }) {
    const [reparsing, setReparsing] = useState(false)
    const [deleting, setDeleting] = useState(false)
    const [confirmDelete, setConfirmDelete] = useState(false)
    const [generating, setGenerating] = useState(false)
    const [genError, setGenError] = useState(null)

    if (!['new_listing', 'interested', 'to_apply'].includes(job.status)) return null

    const handleReparse = async () => {
        setReparsing(true)
        try {
            const res = await fetch(`${API_URL}/jobs/${job.id}/reparse`, { method: 'POST' })
            if (!res.ok) {
                const err = await res.json()
                alert(`Reparse failed: ${err.detail}`)
            }
        } catch (e) {
            alert('Reparse failed. Check server logs.')
        } finally {
            setReparsing(false)
        }
    }

    const handleGenerate = async () => {
        setGenerating(true)
        setGenError(null)
        try {
            const res = await fetch(`${API_URL}/jobs/${job.id}/process`, { method: 'POST' })
            if (res.ok) {
                onRefresh()
            } else {
                const err = await res.json()
                setGenError(err.detail || 'Generation failed')
            }
        } catch (e) {
            setGenError('Generation failed — check server logs')
        } finally {
            setGenerating(false)
        }
    }

    const handleDelete = async () => {
        setDeleting(true)
        try {
            const res = await fetch(`${API_URL}/jobs/${job.id}`, { method: 'DELETE' })
            if (res.ok) {
                onRefresh()
            } else {
                const err = await res.json()
                alert(`Delete failed: ${err.detail}`)
                setDeleting(false)
                setConfirmDelete(false)
            }
        } catch (e) {
            alert('Delete failed. Check server logs.')
            setDeleting(false)
            setConfirmDelete(false)
        }
    }

    return (
        <div className="space-y-2 pt-2 border-t border-gray-200 mt-2">
            <div className="flex items-center gap-2">
                <span className="text-xs text-gray-400 mr-1">Actions:</span>

                <button
                    onClick={onEdit}
                    className="px-3 py-1.5 text-sm bg-gray-100 text-gray-700 rounded hover:bg-gray-200 transition-colors"
                >
                    ✏️ Edit
                </button>

                {['interested', 'to_apply'].includes(job.status) && (
                    <button
                        onClick={handleGenerate}
                        disabled={generating}
                        className="px-3 py-1.5 text-sm bg-green-600 text-white rounded hover:bg-green-700 transition-colors disabled:opacity-50 flex items-center gap-1"
                    >
                        {generating ? '⏳ Generating...' : '✨ Generate Resume & CL'}
                    </button>
                )}

                {job.status !== 'new_listing' && (
                    <button
                        onClick={handleReparse}
                        disabled={reparsing}
                        className="px-3 py-1.5 text-sm bg-yellow-100 text-yellow-800 rounded hover:bg-yellow-200 transition-colors disabled:opacity-50"
                    >
                        {reparsing ? '⏳ Reparsing...' : '🔄 Reparse Folder'}
                    </button>
                )}

                {!confirmDelete ? (
                    <button
                        onClick={() => setConfirmDelete(true)}
                        className="px-3 py-1.5 text-sm bg-red-100 text-red-700 rounded hover:bg-red-200 transition-colors ml-auto"
                    >
                        🗑 Delete
                    </button>
                ) : (
                    <div className="flex items-center gap-2 ml-auto">
                        <span className="text-sm text-red-700 font-medium">Delete job + folder?</span>
                        <button
                            onClick={handleDelete}
                            disabled={deleting}
                            className="px-3 py-1.5 text-sm bg-red-600 text-white rounded hover:bg-red-700 disabled:opacity-50"
                        >
                            {deleting ? 'Deleting...' : 'Yes, delete'}
                        </button>
                        <button
                            onClick={() => setConfirmDelete(false)}
                            className="px-3 py-1.5 text-sm bg-gray-200 text-gray-700 rounded hover:bg-gray-300"
                        >
                            Cancel
                        </button>
                    </div>
                )}
            </div>

            {genError && (
                <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded px-3 py-2">
                    Generation failed: {genError}
                </div>
            )}
        </div>
    )
}

// JobRow component with expandable details
function JobRow({ job, showWorkflow = true, onRefresh }) {
    const [isExpanded, setIsExpanded] = useState(false)
    const [jobDetails, setJobDetails] = useState(null)
    const [skipReasons, setSkipReasons] = useState([])
    const [showEditModal, setShowEditModal] = useState(false)
    const [linkChecking, setLinkChecking] = useState(false)
    const [linkStatus, setLinkStatus] = useState(null) // null | true | false
    const [scoring, setScoring] = useState(false)
    const [findingUrl, setFindingUrl] = useState(false)
    const [urlCandidates, setUrlCandidates] = useState(null) // null = not searched yet
    const [googleSearchUrl, setGoogleSearchUrl] = useState(null)

    const getStatusColor = (status) => {
        const colors = {
            'new_listing': 'bg-blue-100 text-blue-800',
            'interested': 'bg-purple-100 text-purple-800',
            'generating': 'bg-yellow-100 text-yellow-800',
            'ready_to_apply': 'bg-green-100 text-green-800',
            'applied': 'bg-indigo-100 text-indigo-800',
            'skipped': 'bg-gray-100 text-gray-600',
            'not_responded': 'bg-orange-100 text-orange-800',
            'responded_rejected': 'bg-red-100 text-red-800',
            'interview_phone_screen': 'bg-purple-100 text-purple-800',
            'interview_technical': 'bg-purple-100 text-purple-800',
            'interview_onsite': 'bg-purple-100 text-purple-800',
            'interview_rejected': 'bg-red-100 text-red-800',
            'offer': 'bg-green-100 text-green-800',
        }
        return colors[status] || 'bg-gray-100 text-gray-800'
    }

    const getStatusLabel = (status) => {
        const labels = {
            'new_listing': '🆕 New',
            'interested': '👍 Interested',
            'generating': '⚙️ Generating...',
            'ready_to_apply': '✅ Ready',
            'applied': '📤 Applied',
            'skipped': '🚫 Skipped',
            'not_responded': '⏳ No Response',
            'responded_rejected': '❌ Rejected',
            'interview_phone_screen': '📞 Phone Screen',
            'interview_technical': '💻 Technical',
            'interview_onsite': '🏢 Onsite',
            'interview_rejected': '❌ Interview Rejected',
            'offer': '🎉 Offer',
        }
        return labels[status] || status
    }

    const fetchJobDetails = async () => {
        try {
            const response = await fetch(`${API_URL}/jobs/${job.id}`)
            const data = await response.json()
            setJobDetails(data)

            // Fetch skip reasons if skipped
            if (job.status === 'skipped') {
                const reasonsResponse = await fetch(`${API_URL}/jobs/${job.id}/skip-reasons`)
                const reasonsData = await reasonsResponse.json()
                setSkipReasons(reasonsData)
            }
        } catch (error) {
            console.error('Error fetching job details:', error)
        }
    }

    const handleUpdate = async () => {
        // Refresh the entire job list from parent
        if (onRefresh) {
            await onRefresh()
        }
        // Also refresh local details if expanded
        if (isExpanded) {
            await fetchJobDetails()
        }
    }

    const handleVerifyLink = async (e) => {
        e.stopPropagation()
        setLinkChecking(true)
        try {
            const res = await fetch(`${API_URL}/jobs/${job.id}/verify-link`, { method: 'POST' })
            const data = await res.json()
            setLinkStatus(data.link_verified === null ? 'unknown' : data.link_verified)
        } catch {
            setLinkStatus(false)
        } finally {
            setLinkChecking(false)
        }
    }

    const toggleExpand = () => {
        if (!isExpanded && !jobDetails) {
            fetchJobDetails()
        }
        setIsExpanded(!isExpanded)
    }

    const handleScore = async (e) => {
        e.stopPropagation()
        setScoring(true)
        try {
            await fetch(`${API_URL}/jobs/${job.id}/score`, { method: 'POST' })
            if (onRefresh) await onRefresh()
        } finally {
            setScoring(false)
        }
    }

    const handleFindUrl = async (e) => {
        e.stopPropagation()
        setFindingUrl(true)
        try {
            const res = await fetch(`${API_URL}/jobs/${job.id}/find-url`, { method: 'POST' })
            const data = await res.json()
            setUrlCandidates(data.candidates || [])
            setGoogleSearchUrl(data.google_search_url)
        } finally {
            setFindingUrl(false)
        }
    }

    const handleUseUrl = async (url) => {
        await fetch(`${API_URL}/jobs/${job.id}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ job_url: url })
        })
        setUrlCandidates(null)
        setLinkStatus(null)
        if (onRefresh) await onRefresh()
    }

    const verdictLabel = (verdict) => {
        const labels = {
            'strong_match': '✅ Strong Match',
            'good_match': '👍 Good Match',
            'stretch': '⚠️ Stretch',
            'skip': '🚫 Skip',
        }
        return labels[verdict] || verdict || ''
    }

    return (
        <div className={`border rounded-lg overflow-hidden transition-all ${job.status === 'skipped' ? 'bg-gray-50 opacity-75' : 'bg-white'
            }`}>
            {/* Compact Row */}
            <div
                className="p-4 cursor-pointer hover:bg-gray-50 transition-colors"
                onClick={toggleExpand}
            >
                <div className="flex items-start justify-between gap-4">
                    <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-3 mb-2">
                            <h3 className="font-semibold text-lg text-gray-900 truncate">
                                {job.role}
                            </h3>
                            <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(job.status)}`}>
                                {getStatusLabel(job.status)}
                            </span>
                        </div>
                        <div className="flex items-center gap-4 text-sm text-gray-600">
                            <span className="font-medium">{job.company}</span>
                            <span>•</span>
                            <span>{job.location || 'Location TBD'}</span>
                            <span>•</span>
                            <span className="capitalize">{job.work_mode || 'remote'}</span>
                            {job.salary_range && (
                                <>
                                    <span>•</span>
                                    <span>{job.salary_range}</span>
                                </>
                            )}
                        </div>
                        {job.status === 'skipped' && skipReasons.length > 0 && (
                            <div className="flex gap-2 mt-2">
                                {skipReasons.map(reason => (
                                    <span key={reason.id} className="px-2 py-1 bg-gray-200 text-gray-700 rounded-full text-xs">
                                        {reason.reason_text}
                                    </span>
                                ))}
                            </div>
                        )}
                    </div>
                    <div className="flex items-center gap-3">
                        {job.fit_score != null ? (
                            <div className="flex flex-col items-center gap-0.5 cursor-pointer" onClick={handleScore}>
                                <FitScoreRing score={job.fit_score} size={48} />
                                <div className="text-xs text-gray-500">Match</div>
                            </div>
                        ) : (
                            <button
                                onClick={handleScore}
                                disabled={scoring}
                                className="px-3 py-1.5 text-xs bg-indigo-50 text-indigo-700 border border-indigo-200 rounded-lg hover:bg-indigo-100 transition-colors disabled:opacity-50"
                            >
                                {scoring ? '⏳ Scoring...' : '✦ Score'}
                            </button>
                        )}
                        <button className="text-gray-400 hover:text-gray-600 transition-colors">
                            {isExpanded ? '▼' : '▶'}
                        </button>
                    </div>
                </div>
            </div>

            {/* Expanded Details */}
            {isExpanded && jobDetails && (
                <div className="border-t bg-gray-50 p-4 space-y-4">
                    {/* Fit Analysis */}
                    {job.fit_score != null && (
                        <div className="p-3 bg-white rounded-lg border border-gray-200">
                            <div className="text-sm font-medium text-gray-700 mb-2">
                                Fit Analysis — {verdictLabel(job.fit_verdict)}
                            </div>
                            {job.fit_summary && (
                                <p className="text-sm text-gray-600 mb-3">{job.fit_summary}</p>
                            )}
                            <div className="flex flex-wrap gap-2">
                                {(() => {
                                    try {
                                        const strengths = JSON.parse(job.fit_strengths || '[]')
                                        return strengths.map((s, i) => (
                                            <span key={i} className="px-2 py-0.5 bg-green-50 text-green-700 border border-green-200 rounded-full text-xs">{s}</span>
                                        ))
                                    } catch { return null }
                                })()}
                                {(() => {
                                    try {
                                        const gaps = JSON.parse(job.fit_gaps || '[]')
                                        return gaps.map((g, i) => (
                                            <span key={i} className="px-2 py-0.5 bg-amber-50 text-amber-700 border border-amber-200 rounded-full text-xs">{g}</span>
                                        ))
                                    } catch { return null }
                                })()}
                            </div>
                        </div>
                    )}

                    {/* Job Description */}
                    {jobDetails.notes && (
                        <div>
                            <h4 className="font-semibold text-gray-900 mb-2">Job Description</h4>
                            <div className="prose prose-sm max-w-none bg-white p-4 rounded border">
                                <pre className="whitespace-pre-wrap font-sans text-sm text-gray-700">
                                    {jobDetails.notes}
                                </pre>
                            </div>
                        </div>
                    )}

                    {/* Workflow Components */}
                    {showWorkflow && (
                        <>
                            <InterestedWorkflow job={job} onUpdate={handleUpdate} />
                            <ApplicationWorkflow job={job} onUpdate={handleUpdate} />
                            {job.status === 'skipped' && (
                                <div className="flex justify-end">
                                    <UnskipButton job={job} onUpdate={handleUpdate} />
                                </div>
                            )}
                        </>
                    )}

                    {/* Apply Button */}
                    {job.job_url && (
                        <div className="flex items-center gap-3 flex-wrap">
                            <a
                                href={job.job_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="px-6 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors inline-block"
                            >
                                View Job Posting →
                            </a>
                            {job.job_url?.includes('linkedin.com') && (
                                <span className="text-xs text-amber-600 bg-amber-50 px-2 py-0.5 rounded border border-amber-200">
                                    ⚠️ LinkedIn — may be dead
                                </span>
                            )}
                            <button
                                onClick={handleVerifyLink}
                                disabled={linkChecking}
                                className="px-3 py-2 text-sm border border-gray-300 rounded-lg text-gray-600 hover:bg-gray-50 transition-colors disabled:opacity-50"
                                title="Check if posting is still live"
                            >
                                {linkChecking ? '⏳ Checking...' : '🔗 Check Link'}
                            </button>
                            {linkStatus === true && <span className="text-sm text-green-600 font-medium">✅ Live</span>}
                            {linkStatus === false && <span className="text-sm text-red-600 font-medium">❌ Dead — update URL via Edit</span>}
                            {linkStatus === 'unknown' && <span className="text-sm text-amber-600 font-medium">⚠️ Can't verify (auth required)</span>}
                            {(job.job_url?.includes('linkedin.com') || linkStatus === false) && (
                                <button
                                    onClick={handleFindUrl}
                                    disabled={findingUrl}
                                    className="px-3 py-2 text-sm border border-indigo-300 bg-indigo-50 text-indigo-700 rounded-lg hover:bg-indigo-100 transition-colors disabled:opacity-50"
                                >
                                    {findingUrl ? '⏳ Searching...' : '🔍 Find URL'}
                                </button>
                            )}
                        </div>
                    )}
                    {!job.job_url && (
                        <button
                            onClick={handleFindUrl}
                            disabled={findingUrl}
                            className="px-3 py-2 text-sm border border-indigo-300 bg-indigo-50 text-indigo-700 rounded-lg hover:bg-indigo-100 transition-colors disabled:opacity-50"
                        >
                            {findingUrl ? '⏳ Searching...' : '🔍 Find URL'}
                        </button>
                    )}

                    {/* URL Candidates Panel */}
                    {urlCandidates !== null && (
                        <div className="p-3 bg-indigo-50 rounded-lg border border-indigo-200 space-y-2">
                            <div className="text-sm font-semibold text-indigo-800">
                                {urlCandidates.length > 0 ? 'Apply through:' : 'No direct links found'}
                            </div>
                            {urlCandidates.map((c, i) => (
                                <div key={i} className="flex items-center justify-between gap-3 bg-white rounded-lg px-3 py-2 border border-gray-200">
                                    <div className="min-w-0 flex-1">
                                        <span className={`text-xs font-medium ${c.rank === 1 ? 'text-green-700' : c.rank <= 3 ? 'text-gray-600' : 'text-orange-500'}`}>
                                            {c.recommended && '⭐ '}{c.label}
                                        </span>
                                        <div className="text-xs text-gray-400 truncate">{c.url}</div>
                                    </div>
                                    <button
                                        onClick={() => handleUseUrl(c.url)}
                                        className="px-3 py-1.5 text-xs bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 flex-shrink-0"
                                    >
                                        Use This
                                    </button>
                                </div>
                            ))}
                            {googleSearchUrl && (
                                <a
                                    href={googleSearchUrl}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="block text-center text-xs text-indigo-600 underline pt-1 hover:text-indigo-800"
                                >
                                    🔎 Search Google manually
                                </a>
                            )}
                            <button
                                onClick={() => setUrlCandidates(null)}
                                className="text-xs text-gray-400 hover:text-gray-600"
                            >
                                Dismiss
                            </button>
                        </div>
                    )}

                    {/* Edit / Reparse / Delete */}
                    <EditReparseDelete
                        job={job}
                        onEdit={() => setShowEditModal(true)}
                        onRefresh={onRefresh}
                    />
                </div>
            )}

            {/* Edit Modal */}
            <AddJobModal
                isOpen={showEditModal}
                onClose={() => setShowEditModal(false)}
                onJobAdded={() => { setShowEditModal(false); handleUpdate() }}
                initialValues={{
                    company: job.company,
                    role: job.role,
                    job_url: job.job_url || '',
                    location: job.location || '',
                    work_mode: job.work_mode || 'remote',
                    salary_range: job.salary_range || '',
                    description: job.description || '',
                }}
                jobId={job.id}
            />
        </div>
    )
}

// Main App Component
function App() {
    const [activeTab, setActiveTab] = useState('listings')
    const [jobs, setJobs] = useState([])
    const [loading, setLoading] = useState(true)
    const [showAddJobModal, setShowAddJobModal] = useState(false)
    const [tabCounts, setTabCounts] = useState({ listings: 0, applications: 0 })

    useEffect(() => {
        fetchData()
        fetchTabCounts()
    }, [activeTab])

    const fetchTabCounts = async () => {
        try {
            const [listingsRes, appRes] = await Promise.all([
                fetch(`${API_URL}/jobs/listings`),
                fetch(`${API_URL}/jobs/applications`)
            ])
            const listings = await listingsRes.json()
            const applications = await appRes.json()

            // Filter listings: exclude skipped
            const activeListings = listings.filter(job => job.status !== 'skipped')

            setTabCounts({
                listings: activeListings.length,
                applications: applications.length
            })
        } catch (error) {
            console.error('Error fetching counts:', error)
        }
    }

    const fetchData = async () => {
        setLoading(true)
        try {
            let endpoint
            if (activeTab === 'listings') endpoint = '/jobs/listings'
            else if (activeTab === 'applications') endpoint = '/jobs/applications'
            else endpoint = '/jobs/discovered'

            const response = await fetch(`${API_URL}${endpoint}`)
            const data = await response.json()
            setJobs(data)

            // Allow time for state update then refresh counts
            fetchTabCounts()
        } catch (error) {
            console.error('Error fetching data:', error)
        }
        setLoading(false)
    }

    // Separate skipped jobs for listings tab
    const activeJobs = jobs.filter(job => job.status !== 'skipped')
    const skippedJobs = jobs.filter(job => job.status === 'skipped')
    const [showSkipped, setShowSkipped] = useState(false)

    return (
        <div className="min-h-screen bg-gray-100">
            <div className="max-w-7xl mx-auto p-6">
                {/* Header */}
                <div className="mb-8">
                    <h1 className="text-4xl font-bold text-gray-900 mb-2">Job Application Portal</h1>
                    <p className="text-gray-600">Track and manage your job applications</p>
                </div>

                {/* Tabs */}
                <div className="flex gap-2 mb-6">
                    <button
                        onClick={() => setActiveTab('listings')}
                        className={`px-6 py-3 rounded-lg font-medium transition-colors ${activeTab === 'listings'
                            ? 'bg-blue-600 text-white'
                            : 'bg-white text-gray-700 hover:bg-gray-50'
                            }`}
                    >
                        Job Listings ({tabCounts.listings})
                    </button>
                    <button
                        onClick={() => setActiveTab('applications')}
                        className={`px-6 py-3 rounded-lg font-medium transition-colors ${activeTab === 'applications'
                            ? 'bg-blue-600 text-white'
                            : 'bg-white text-gray-700 hover:bg-gray-50'
                            }`}
                    >
                        Applications ({tabCounts.applications})
                    </button>
                    <button
                        onClick={() => setActiveTab('discovery')}
                        className={`px-6 py-3 rounded-lg font-medium transition-colors ${activeTab === 'discovery'
                            ? 'bg-blue-600 text-white'
                            : 'bg-white text-gray-700 hover:bg-gray-50'
                            }`}
                    >
                        🔍 Discovery
                    </button>
                    <button
                        onClick={() => setActiveTab('settings')}
                        className={`px-6 py-3 rounded-lg font-medium transition-colors ${activeTab === 'settings'
                            ? 'bg-blue-600 text-white'
                            : 'bg-white text-gray-700 hover:bg-gray-50'
                            }`}
                    >
                        ⚙️ Settings
                    </button>
                </div>

                {/* Content */}
                {loading ? (
                    <div className="text-center py-12">
                        <div className="text-gray-500">Loading...</div>
                    </div>
                ) : (
                    <div className="space-y-4">
                        {activeTab === 'listings' && (
                            <>
                                {/* Add Job Button */}
                                <div className="flex justify-between items-center mb-4">
                                    <h2 className="text-2xl font-bold text-gray-900">📋 Job Listings</h2>
                                    <button
                                        onClick={() => setShowAddJobModal(true)}
                                        className="px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors flex items-center gap-2"
                                    >
                                        ➕ Add Job
                                    </button>
                                </div>

                                {/* Active Jobs */}
                                {activeJobs.length === 0 ? (
                                    <div className="bg-white rounded-lg p-8 text-center text-gray-500">
                                        No job listings found
                                    </div>
                                ) : (
                                    activeJobs.map(job => (
                                        <JobRow key={job.id} job={job} showWorkflow={true} onRefresh={fetchData} />
                                    ))
                                )}

                                {/* Skipped Section */}
                                {skippedJobs.length > 0 && (
                                    <div className="mt-8">
                                        <button
                                            onClick={() => setShowSkipped(!showSkipped)}
                                            className="w-full bg-gray-200 hover:bg-gray-300 transition-colors p-4 rounded-lg flex items-center justify-between text-gray-700 font-medium"
                                        >
                                            <span>Skipped ({skippedJobs.length})</span>
                                            <span>{showSkipped ? '▼' : '▶'}</span>
                                        </button>
                                        {showSkipped && (
                                            <div className="mt-4 space-y-4">
                                                {skippedJobs.map(job => (
                                                    <JobRow key={job.id} job={job} showWorkflow={true} onRefresh={fetchData} />
                                                ))}
                                            </div>
                                        )}
                                    </div>
                                )}
                            </>
                        )}

                        {activeTab === 'applications' && (
                            <>
                                {jobs.length === 0 ? (
                                    <div className="bg-white rounded-lg p-8 text-center text-gray-500">
                                        No applications yet
                                    </div>
                                ) : (
                                    jobs.map(job => (
                                        <JobRow key={job.id} job={job} showWorkflow={true} onRefresh={fetchData} />
                                    ))
                                )}
                            </>
                        )}

                        {activeTab === 'discovery' && (
                            <>
                                <DiscoveryControls onDiscoveryComplete={fetchData} />
                                <DiscoveryStats jobs={jobs} />
                                <DiscoveredJobsList />
                            </>
                        )}

                        {activeTab === 'settings' && (
                            <AISettingsPanel />
                        )}
                    </div>
                )}
            </div>

            {/* Add Job Modal */}
            <AddJobModal
                isOpen={showAddJobModal}
                onClose={() => setShowAddJobModal(false)}
                onJobAdded={fetchData}
            />
        </div>
    )
}

export default App
