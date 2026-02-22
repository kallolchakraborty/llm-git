DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LLM-Git Dashboard</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
    <script src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
        body { font-family: 'Inter', sans-serif; background: #0a0a0a; color: #ededed; overflow-x: hidden; }
        .glass { background: rgba(255, 255, 255, 0.03); backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.05); }
        .glow { box-shadow: 0 0 20px rgba(59, 130, 246, 0.2); }
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #333; border-radius: 10px; }
    </style>
</head>
<body class="p-8">
    <div id="root"></div>

    <script>
        const { useState, useEffect } = React;

        const App = () => {
            const [data, setData] = useState({ commits: [], branches: {}, tags: {}, currentBranch: '' });
            const [selectedCommit, setSelectedCommit] = useState(null);

            useEffect(() => {
                fetch('/data')
                    .then(res => res.json())
                    .then(json => {
                        const commits = Array.isArray(json) ? json : (json.commits || []);
                        const branches = json.branches || {};
                        const tags = json.tags || {};
                        const currentBranch = json.currentBranch || '';
                        
                        const sortedCommits = [...commits].reverse();
                        setData({ commits: sortedCommits, branches, tags, currentBranch });
                        if (sortedCommits.length > 0) setSelectedCommit(sortedCommits[0]);
                    });
            }, []);

            const getCommitById = (id) => data.commits.find(c => c.id === id);

            return React.createElement('div', { className: 'max-w-7xl mx-auto' }, 
                React.createElement('header', { className: 'mb-12 flex justify-between items-center' },
                    React.createElement('div', {},
                        React.createElement('h1', { className: 'text-4xl font-bold bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent' }, 'LLM-Git'),
                        React.createElement('div', { className: 'flex items-center gap-3 mt-2' },
                            React.createElement('p', { className: 'text-gray-400' }, 'Semantic Source Control for AI Development'),
                            React.createElement('span', { className: 'text-gray-600' }, '•'),
                            React.createElement('span', { className: 'text-blue-400 font-mono text-sm' }, `branch: ${data.currentBranch || 'DETACHED'}`)
                        )
                    ),
                    React.createElement('div', { className: 'flex gap-4' },
                        React.createElement('div', { className: 'px-4 py-2 glass rounded-full text-sm text-blue-400' }, `Commits: ${data.commits.length}`),
                        React.createElement('div', { className: 'px-4 py-2 glass rounded-full text-sm text-purple-400' }, `Branches: ${Object.keys(data.branches).length}`),
                        React.createElement('div', { className: 'px-4 py-2 glass rounded-full text-sm text-yellow-500' }, `Tags: ${Object.keys(data.tags).length}`)
                    )
                ),
                React.createElement('div', { className: 'grid grid-cols-12 gap-8' },
                    // Sidebar
                    React.createElement('div', { className: 'col-span-4 space-y-4 max-h-[80vh] overflow-y-auto pr-2' },
                        data.commits.map(commit => {
                            const isSelected = selectedCommit?.id === commit.id;
                            const branchTips = Object.entries(data.branches).filter(([name, tip]) => tip === commit.id).map(([name]) => name);
                            const commitTags = Object.entries(data.tags).filter(([name, tip]) => tip === commit.id).map(([name]) => name);
                            
                            return React.createElement('div', {
                                key: commit.id,
                                onClick: () => setSelectedCommit(commit),
                                className: `p-4 rounded-xl cursor-pointer transition-all ${isSelected ? 'glass border-blue-500 glow bg-blue-500/10' : 'glass hover:bg-white/5'}`
                            },
                                React.createElement('div', { className: 'flex justify-between items-start mb-2' },
                                    React.createElement('div', { className: 'flex flex-wrap items-center gap-1.5' },
                                        React.createElement('span', { className: 'text-xs font-mono text-gray-500 mr-1' }, commit.id.slice(0, 8)),
                                        branchTips.map(branch => 
                                            React.createElement('span', { key: branch, className: 'px-2 py-0.5 rounded-md bg-purple-500/20 text-purple-400 text-[10px] font-bold border border-purple-500/10' }, branch)
                                        ),
                                        commitTags.map(tag => 
                                            React.createElement('span', { key: tag, className: 'px-2 py-0.5 rounded-md bg-yellow-500/20 text-yellow-500 text-[10px] font-bold border border-yellow-500/10' }, tag)
                                        )
                                    ),
                                    React.createElement('span', { className: 'text-[10px] text-gray-500' }, new Date(commit.timestamp).toLocaleDateString())
                                ),
                                React.createElement('h3', { className: 'font-semibold truncate' }, commit.message),
                                React.createElement('div', { className: 'mt-2 flex items-center text-xs text-gray-500' },
                                    React.createElement('span', { className: 'px-2 py-0.5 rounded bg-gray-800 mr-2 border border-white/5' }, commit.model),
                                    React.createElement('span', {}, `${Object.keys(commit.snapshot).length} files`)
                                )
                            );
                        })
                    ),
                    // Main Content
                    selectedCommit && React.createElement('div', { className: 'col-span-8 space-y-6' },
                        React.createElement('div', { className: 'p-8 glass rounded-2xl' },
                            React.createElement('h2', { className: 'text-3xl font-bold mb-6' }, selectedCommit.message),
                            
                            React.createElement('div', { className: 'grid grid-cols-3 gap-4 mb-8' },
                                React.createElement('div', { className: 'p-4 bg-white/5 rounded-xl border border-white/5' },
                                    React.createElement('label', { className: 'text-[10px] text-gray-500 uppercase tracking-widest' }, 'Intent'),
                                    React.createElement('p', { className: 'mt-1 text-yellow-400 italic text-sm' }, selectedCommit.intent || 'No intent provided')
                                ),
                                React.createElement('div', { className: 'p-4 bg-white/5 rounded-xl border border-white/5' },
                                    React.createElement('label', { className: 'text-[10px] text-gray-500 uppercase tracking-widest' }, 'Model'),
                                    React.createElement('p', { className: 'mt-1 text-blue-400 font-medium' }, selectedCommit.model)
                                ),
                                React.createElement('div', { className: 'p-4 bg-white/5 rounded-xl border border-white/5' },
                                    React.createElement('label', { className: 'text-[10px] text-gray-500 uppercase tracking-widest' }, 'Parents'),
                                    React.createElement('div', { className: 'mt-1 flex gap-2 overflow-x-auto' }, 
                                        selectedCommit.parent_ids?.length > 0 ? 
                                            selectedCommit.parent_ids.map(pid => 
                                                React.createElement('span', { 
                                                    key: pid,
                                                    onClick: (e) => { e.stopPropagation(); setSelectedCommit(getCommitById(pid)); },
                                                    className: 'px-2 py-0.5 rounded bg-gray-700 text-gray-300 text-[10px] font-mono hover:bg-gray-600 cursor-pointer transition-colors'
                                                }, pid.slice(0, 8))
                                            ) : 
                                            React.createElement('span', { className: 'text-gray-600 text-[10px]' }, 'None (Initial)')
                                    )
                                )
                            ),

                            React.createElement('div', { className: 'mb-8' },
                                React.createElement('label', { className: 'text-[10px] text-gray-500 uppercase tracking-widest block mb-2' }, 'The Prompt'),
                                React.createElement('div', { className: 'p-4 bg-black/40 rounded-xl border border-white/10 font-mono text-sm leading-relaxed text-gray-300' }, 
                                    selectedCommit.prompt || 'No prompt recorded'
                                )
                            ),

                            React.createElement('div', {},
                                React.createElement('label', { className: 'text-[10px] text-gray-500 uppercase tracking-widest block mb-3' }, 'Snapshot Files'),
                                React.createElement('div', { className: 'grid grid-cols-2 gap-2' },
                                    Object.keys(selectedCommit.snapshot).map(file => 
                                        React.createElement('div', { key: file, className: 'flex items-center p-2 rounded-lg bg-white/5 text-xs text-gray-400 border border-white/5' },
                                            React.createElement('div', { className: 'w-1.5 h-1.5 rounded-full bg-blue-500/50 mr-3' }),
                                            React.createElement('span', { className: 'truncate' }, file)
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            );
        };

        const root = ReactDOM.createRoot(document.getElementById('root'));
        root.render(React.createElement(App));
    </script>
</body>
</html>
"""
