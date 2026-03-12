import { useState, useEffect } from 'react'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

const EMPTY_FORM = {
    company: '',
    role: '',
    job_url: '',
    location: '',
    work_mode: 'remote',
    salary_range: '',
    description: ''
}

export default function AddJobModal({ isOpen, onClose, onJobAdded, initialValues = null, jobId = null }) {
    const isEditMode = Boolean(jobId)

    const [formData, setFormData] = useState(EMPTY_FORM)
    const [submitting, setSubmitting] = useState(false)

    // Populate form when modal opens (edit mode) or reset (add mode)
    useEffect(() => {
        if (isOpen) {
            setFormData(initialValues ? { ...EMPTY_FORM, ...initialValues } : EMPTY_FORM)
        }
    }, [isOpen, initialValues])

    const handleSubmit = async (e) => {
        e.preventDefault()
        setSubmitting(true)

        try {
            let response
            if (isEditMode) {
                response = await fetch(`${API_URL}/jobs/${jobId}`, {
                    method: 'PATCH',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        company: formData.company,
                        role: formData.role,
                        job_url: formData.job_url,
                        location: formData.location,
                        work_mode: formData.work_mode,
                        salary_range: formData.salary_range,
                        description: formData.description,
                    })
                })
            } else {
                response = await fetch(`${API_URL}/jobs/manual`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(formData)
                })
            }

            if (response.ok) {
                onJobAdded()
                onClose()
            } else {
                alert(`Failed to ${isEditMode ? 'update' : 'add'} job. Please check the form and try again.`)
            }
        } catch (error) {
            console.error('Error:', error)
            alert(`Failed to ${isEditMode ? 'update' : 'add'} job. Please try again.`)
        } finally {
            setSubmitting(false)
        }
    }

    if (!isOpen) return null

    return (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-6 max-w-2xl w-full mx-4 max-h-[90vh] overflow-y-auto">
                <div className="flex justify-between items-center mb-4">
                    <h2 className="text-2xl font-bold text-gray-900">
                        {isEditMode ? '✏️ Edit Job' : '➕ Add Job Manually'}
                    </h2>
                    <button onClick={onClose} className="text-gray-500 hover:text-gray-700 text-2xl">×</button>
                </div>

                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Company <span className="text-red-500">*</span>
                        </label>
                        <input
                            type="text"
                            required
                            value={formData.company}
                            onChange={(e) => setFormData({ ...formData, company: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            placeholder="e.g., Google, Amazon, etc."
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Role/Title <span className="text-red-500">*</span>
                        </label>
                        <input
                            type="text"
                            required
                            value={formData.role}
                            onChange={(e) => setFormData({ ...formData, role: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            placeholder="e.g., Senior DevOps Engineer"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Job URL <span className="text-red-500">*</span>
                        </label>
                        <input
                            type="url"
                            required
                            value={formData.job_url}
                            onChange={(e) => setFormData({ ...formData, job_url: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            placeholder="https://..."
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Location</label>
                        <input
                            type="text"
                            value={formData.location}
                            onChange={(e) => setFormData({ ...formData, location: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            placeholder="e.g., Remote, USA, San Francisco, etc."
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Work Mode</label>
                        <select
                            value={formData.work_mode}
                            onChange={(e) => setFormData({ ...formData, work_mode: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                        >
                            <option value="remote">Remote</option>
                            <option value="hybrid">Hybrid</option>
                            <option value="onsite">Onsite</option>
                        </select>
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Salary Range</label>
                        <input
                            type="text"
                            value={formData.salary_range}
                            onChange={(e) => setFormData({ ...formData, salary_range: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            placeholder="e.g., $120k - $180k"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">Description/Notes</label>
                        <textarea
                            value={formData.description}
                            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                            rows={4}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            placeholder="Job description, requirements, notes, etc."
                        />
                    </div>

                    <div className="flex gap-3 pt-4">
                        <button
                            type="submit"
                            disabled={submitting}
                            className="flex-1 px-6 py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                        >
                            {submitting
                                ? (isEditMode ? 'Saving...' : 'Adding...')
                                : (isEditMode ? '✏️ Save Changes' : '➕ Add Job')}
                        </button>
                        <button
                            type="button"
                            onClick={onClose}
                            className="px-6 py-3 bg-gray-200 text-gray-700 rounded-lg font-medium hover:bg-gray-300 transition-colors"
                        >
                            Cancel
                        </button>
                    </div>
                </form>
            </div>
        </div>
    )
}
