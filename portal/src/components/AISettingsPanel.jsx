import { useState, useEffect } from 'react'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

const SKILL_LEVELS = ['expert', 'proficient', 'learning']

function SkillsProfileEditor() {
    const [profile, setProfile] = useState(null)
    const [loading, setLoading] = useState(true)
    const [saving, setSaving] = useState(false)
    const [savedMsg, setSavedMsg] = useState(false)
    const [newSkill, setNewSkill] = useState({ expert: '', proficient: '', learning: '' })

    useEffect(() => {
        fetch(`${API_URL}/settings/skills-profile`)
            .then(r => r.json())
            .then(data => { setProfile(data); setLoading(false) })
            .catch(() => setLoading(false))
    }, [])

    const removeSkill = (level, idx) => {
        setProfile(p => ({ ...p, [level]: p[level].filter((_, i) => i !== idx) }))
    }

    const addSkill = (level) => {
        const val = newSkill[level].trim()
        if (!val) return
        setProfile(p => ({ ...p, [level]: [...(p[level] || []), val] }))
        setNewSkill(n => ({ ...n, [level]: '' }))
    }

    const handleSave = async () => {
        setSaving(true)
        try {
            await fetch(`${API_URL}/settings/skills-profile`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(profile)
            })
            setSavedMsg(true)
            setTimeout(() => setSavedMsg(false), 2000)
        } finally {
            setSaving(false)
        }
    }

    if (loading) return <div className="text-sm text-gray-500">Loading skills profile...</div>
    if (!profile) return null

    const levelLabel = { expert: 'Expert', proficient: 'Proficient', learning: 'Learning' }

    return (
        <div className="bg-white rounded-lg border border-gray-200 p-6 space-y-5">
            <h2 className="text-xl font-bold text-gray-900">Skills Profile</h2>
            <p className="text-sm text-gray-500">Used by the AI fit scorer. Edit to keep your profile accurate.</p>

            {SKILL_LEVELS.map(level => (
                <div key={level} className="space-y-2">
                    <h3 className="text-sm font-semibold text-gray-700">{levelLabel[level]}</h3>
                    <div className="flex flex-wrap gap-2">
                        {(profile[level] || []).map((skill, idx) => (
                            <span key={idx} className="flex items-center gap-1 px-2 py-1 bg-gray-100 text-gray-700 rounded-full text-xs">
                                {skill}
                                <button onClick={() => removeSkill(level, idx)} className="text-gray-400 hover:text-red-500 ml-0.5">✕</button>
                            </span>
                        ))}
                    </div>
                    <div className="flex gap-2">
                        <input
                            value={newSkill[level]}
                            onChange={e => setNewSkill(n => ({ ...n, [level]: e.target.value }))}
                            onKeyDown={e => e.key === 'Enter' && addSkill(level)}
                            placeholder={`Add ${levelLabel[level].toLowerCase()} skill...`}
                            className="flex-1 px-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                        <button
                            onClick={() => addSkill(level)}
                            className="px-3 py-1.5 text-sm bg-gray-100 text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-200"
                        >
                            Add
                        </button>
                    </div>
                </div>
            ))}

            <div className="flex items-center gap-3 pt-1">
                <button
                    onClick={handleSave}
                    disabled={saving}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors disabled:opacity-50"
                >
                    {saving ? 'Saving...' : 'Save Skills Profile'}
                </button>
                {savedMsg && <span className="text-sm text-green-600 font-medium">Saved!</span>}
            </div>
        </div>
    )
}

export default function AISettingsPanel() {
    const [providers, setProviders] = useState(null)
    const [selectedProvider, setSelectedProvider] = useState('')
    const [selectedModel, setSelectedModel] = useState('')
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState(null)
    const [saving, setSaving] = useState(false)
    const [savedMsg, setSavedMsg] = useState(false)

    const loadData = async () => {
        setLoading(true)
        setError(null)
        try {
            const [providersRes, settingsRes] = await Promise.all([
                fetch(`${API_URL}/providers`),
                fetch(`${API_URL}/settings/ai`)
            ])

            if (!providersRes.ok || !settingsRes.ok) {
                throw new Error('Failed to load AI settings')
            }

            const providersData = await providersRes.json()
            const settingsData = await settingsRes.json()

            setProviders(providersData)
            setSelectedProvider(settingsData.provider)
            setSelectedModel(settingsData.model)
        } catch (err) {
            setError(err.message || 'Failed to load AI settings')
        } finally {
            setLoading(false)
        }
    }

    useEffect(() => {
        loadData()
    }, [])

    const handleProviderChange = (e) => {
        const newProvider = e.target.value
        setSelectedProvider(newProvider)
        // Auto-select that provider's default model
        if (providers && providers[newProvider]) {
            setSelectedModel(providers[newProvider].default_model)
        }
    }

    const handleSave = async () => {
        setSaving(true)
        try {
            const res = await fetch(`${API_URL}/settings/ai`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ provider: selectedProvider, model: selectedModel })
            })
            if (!res.ok) {
                const err = await res.json()
                throw new Error(err.detail || 'Save failed')
            }
            setSavedMsg(true)
            setTimeout(() => setSavedMsg(false), 2000)
        } catch (err) {
            setError(err.message || 'Failed to save settings')
        } finally {
            setSaving(false)
        }
    }

    if (loading) {
        return (
            <div className="bg-white rounded-lg p-8 text-center text-gray-500">
                Loading AI settings...
            </div>
        )
    }

    if (error) {
        return (
            <div className="bg-white rounded-lg p-8 text-center">
                <div className="text-red-600 mb-4">{error}</div>
                <button
                    onClick={loadData}
                    className="px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors"
                >
                    Retry
                </button>
            </div>
        )
    }

    const currentProviderModels = providers && selectedProvider && providers[selectedProvider]
        ? providers[selectedProvider].models
        : []

    return (
        <div className="max-w-lg space-y-6">
            <div className="bg-white rounded-lg border border-gray-200 p-6 space-y-5">
                <h2 className="text-xl font-bold text-gray-900">AI Model Settings</h2>

                {/* Provider dropdown */}
                <div className="space-y-1">
                    <label className="block text-sm font-medium text-gray-700">
                        Default Provider
                    </label>
                    <select
                        value={selectedProvider}
                        onChange={handleProviderChange}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg bg-white text-gray-900 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    >
                        {providers && Object.keys(providers).map(providerKey => (
                            <option key={providerKey} value={providerKey}>
                                {providers[providerKey].label}
                            </option>
                        ))}
                    </select>
                </div>

                {/* Model dropdown */}
                <div className="space-y-1">
                    <label className="block text-sm font-medium text-gray-700">
                        Default Model
                    </label>
                    <select
                        value={selectedModel}
                        onChange={(e) => setSelectedModel(e.target.value)}
                        className="w-full px-3 py-2 border border-gray-300 rounded-lg bg-white text-gray-900 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    >
                        {currentProviderModels.map(model => (
                            <option key={model.id} value={model.id}>
                                {model.label}
                            </option>
                        ))}
                    </select>
                </div>

                {/* Save button + confirmation */}
                <div className="flex items-center gap-3 pt-1">
                    <button
                        onClick={handleSave}
                        disabled={saving}
                        className="px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors disabled:opacity-50 flex items-center gap-2"
                    >
                        {saving ? 'Saving...' : 'Save Default'}
                    </button>
                    {savedMsg && (
                        <span className="text-sm text-green-600 font-medium">Saved!</span>
                    )}
                    {error && !savedMsg && (
                        <span className="text-sm text-red-600">{error}</span>
                    )}
                </div>
            </div>

            <SkillsProfileEditor />
        </div>
    )
}
