import { useState, useEffect } from 'react'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

// Import InterestedWorkflow from App.jsx - we'll need to pass it as a prop or define it here
// For now, let's assume it's available globally or we'll define a simple version

// Discovery Tab Components for App.jsx
// Add these components before the App() function

// DiscoveryControls - Manual trigger for job discovery
function DiscoveryControls({ onDiscoveryComplete }) {
    const [isRunning, setIsRunning] = useState(false)
    const [results, setResults] = useState(null)

    const runDiscovery = async () => {
        setIsRunning(true)
        setResults(null)

        try {
            const response = await fetch(`${API_URL}/discovery/refresh`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            })

            const data = await response.json()

            if (data.success && data.results) {
                setResults(data.results)
                setTimeout(() => {
                    onDiscoveryComplete()
                }, 1500)
            }
        } catch (error) {
            console.error('Discovery error:', error)
            alert('Discovery failed. Please try again.')
        } finally {
            setIsRunning(false)
        }
    }

    return (
        <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-200 mb-6">
            <div className="flex items-center gap-2 mb-4">
                <span className="text-2xl">🔍</span>
                <h2 className="text-xl font-semibold">Job Discovery</h2>
            </div>

            <button
                onClick={runDiscovery}
                disabled={isRunning}
                className={`px-6 py-3 rounded-lg font-medium transition-all ${isRunning
                    ? 'bg-gray-400 cursor-not-allowed'
                    : 'bg-blue-600 hover:bg-blue-700 text-white'
                    }`}
            >
                {isRunning ? (
                    <span className="flex items-center gap-2">
                        <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                        </svg>
                        Searching...
                    </span>
                ) : (
                    '🚀 Find New Jobs'
                )}
            </button>

            {results && (
                <div className="mt-4 p-4 bg-blue-50 rounded-lg">
                    <div className="text-sm space-y-1">
                        <div>✅ Found {results.total_fetched} jobs from sources</div>
                        <div>🎯 {results.role_matched} matched target roles</div>
                        <div>✓ {results.eligible} eligible for review</div>
                        <div>💾 {results.saved} new jobs saved</div>
                        {results.duplicates > 0 && <div>ℹ️ {results.duplicates} duplicates skipped</div>}
                    </div>
                </div>
            )}
        </div>
    )
}

// DiscoveryStats - Statistics display
function DiscoveryStats({ jobs }) {
    const stats = {
        total: jobs.length,
        eligible: jobs.filter(j => j.status === 'new_listing').length,
        skipped: jobs.filter(j => j.status === 'skipped').length,
    }

    return (
        <div className="bg-white p-6 rounded-lg shadow-md border border-gray-200 mb-6">
            <h3 className="text-xl font-bold text-gray-900 mb-4">📊 Discovery Statistics</h3>
            <div className="grid grid-cols-3 gap-4">
                <div className="bg-blue-50 p-4 rounded border border-blue-200">
                    <div className="text-3xl font-bold text-blue-600">{stats.total}</div>
                    <div className="text-sm text-gray-700">Total Discovered</div>
                </div>
                <div className="bg-green-50 p-4 rounded border border-green-200">
                    <div className="text-3xl font-bold text-green-600">{stats.eligible}</div>
                    <div className="text-sm text-gray-700">Eligible</div>
                </div>
                <div className="bg-red-50 p-4 rounded border border-red-200">
                    <div className="text-3xl font-bold text-red-600">{stats.skipped}</div>
                    <div className="text-sm text-gray-700">Skipped</div>
                </div>
            </div>
        </div>
    )
}

// DiscoveredJobsList - List of discovered jobs
function DiscoveredJobsList() {
    const [jobs, setJobs] = useState([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        fetchJobs()
    }, [])

    const fetchJobs = async () => {
        try {
            const response = await fetch(`${API_URL}/jobs/discovered`)
            const data = await response.json()
            setJobs(data)
        } catch (error) {
            console.error('Error fetching discovered jobs:', error)
        } finally {
            setLoading(false)
        }
    }

    if (loading) return <div className="text-center py-8">Loading...</div>

    const eligibleJobs = jobs.filter(j => j.status === 'new_listing')
    const skippedJobs = jobs.filter(j => j.status === 'skipped')

    return (
        <div className="space-y-6">
            {/* Eligible Jobs */}
            <div>
                <h3 className="text-lg font-bold mb-4">🟢 Eligible Jobs ({eligibleJobs.length})</h3>
                {eligibleJobs.length === 0 ? (
                    <div className="bg-white rounded-lg p-8 text-center text-gray-500">
                        No eligible jobs found. Click "Find New Jobs" to discover more.
                    </div>
                ) : (
                    <div className="space-y-4">
                        {eligibleJobs.map(job => (
                            <DiscoveredJobCard key={job.id} job={job} onUpdate={fetchJobs} />
                        ))}
                    </div>
                )}
            </div>

            {/* Skipped Jobs */}
            {skippedJobs.length > 0 && (
                <div>
                    <h3 className="text-lg font-bold mb-4">🔴 Skipped Jobs ({skippedJobs.length})</h3>
                    <div className="space-y-4">
                        {skippedJobs.map(job => (
                            <DiscoveredJobCard key={job.id} job={job} onUpdate={fetchJobs} />
                        ))}
                    </div>
                </div>
            )}
        </div>
    )
}

// DiscoveredJobCard - Individual job card
function DiscoveredJobCard({ job, onUpdate }) {
    const [isExpanded, setIsExpanded] = useState(false)

    return (
        <div className="bg-white rounded-lg p-6 shadow-sm border border-gray-200">
            <div className="flex justify-between items-start mb-3">
                <div>
                    <h3 className="text-lg font-bold text-gray-900">{job.role}</h3>
                    <p className="text-gray-600">{job.company}</p>
                </div>
                <span className={`px-3 py-1 rounded-full text-sm font-medium ${job.status === 'new_listing'
                    ? 'bg-green-100 text-green-800 border border-green-300'
                    : 'bg-red-100 text-red-800 border border-red-300'
                    }`}>
                    {job.status === 'new_listing' ? '🟢 Eligible' : '🔴 Skipped'}
                </span>
            </div>

            <div className="flex flex-wrap gap-2 mb-3">
                {job.location && (
                    <span className="text-sm bg-gray-100 px-2 py-1 rounded">📍 {job.location}</span>
                )}
                {job.work_mode && (
                    <span className="text-sm bg-blue-100 px-2 py-1 rounded">💼 {job.work_mode}</span>
                )}
                {job.salary_range && (
                    <span className="text-sm bg-green-100 px-2 py-1 rounded">💰 {job.salary_range}</span>
                )}
                {job.source && (
                    <span className="text-sm bg-purple-100 px-2 py-1 rounded">🔗 {job.source}</span>
                )}
            </div>

            {/* Eligibility Warning */}
            {job.eligibility_reason && job.eligibility_reason.startsWith('⚠️') && (
                <div className="bg-yellow-50 border border-yellow-300 rounded p-2 mb-3">
                    <span className="text-sm text-yellow-900">{job.eligibility_reason}</span>
                </div>
            )}

            {/* Skip Reason */}
            {job.skip_reason && (
                <div className="bg-red-50 border border-red-300 rounded p-2 mb-3">
                    <span className="text-sm text-red-900">❌ {job.skip_reason}</span>
                </div>
            )}

            {/* Description */}
            {job.description && (
                <div className="mb-3">
                    <button
                        onClick={() => setIsExpanded(!isExpanded)}
                        className="text-blue-600 hover:text-blue-700 text-sm font-medium"
                    >
                        {isExpanded ? '▼ Hide' : '▶ Show'} Description
                    </button>
                    {isExpanded && (
                        <div className="mt-2 text-sm text-gray-700 whitespace-pre-wrap max-h-64 overflow-y-auto">
                            {job.description}
                        </div>
                    )}
                </div>
            )}

            {/* Actions */}
            <div className="flex gap-2">
                {job.job_url && (
                    <a
                        href={job.job_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 transition-colors text-sm"
                    >
                        View Job Posting →
                    </a>
                )}
            </div>

            {/* Interested/Skip Workflow for new_listing jobs */}
            {job.status === 'new_listing' && (
                <div className="mt-4 text-sm text-gray-600">
                    <p>Use the "Interested" or "Skip" buttons in the Job Listings tab to manage this job.</p>
                </div>
            )}
        </div>
    )
}

// Export all components
export { DiscoveryControls, DiscoveryStats, DiscoveredJobsList }
