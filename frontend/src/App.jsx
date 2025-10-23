import { useState, useRef } from 'react';
import axios from 'axios';

// J.A.R.V.I.S. Update: Centralized Axios instance for cleaner API calls.
const api = axios.create({
    baseURL: 'http://127.0.0.1:8000',
});

// J.A.R.V.I.S. Update: Centralized error handler for consistent feedback.
const getErrorMessage = (error) => {
    if (error.code === 'ECONNABORTED') {
        return 'Parsing is taking longer than expected... performing a deep scan. Please wait.';
    }
    if (error.response && error.response.data) {
        // For blob errors that need to be read
        if (error.response.data instanceof Blob) {
            return new Promise((resolve) => {
                const reader = new FileReader();
                reader.onload = () => {
                    try {
                        const errorJson = JSON.parse(reader.result);
                        resolve(errorJson.detail || 'Failed to process request.');
                    } catch (e) {
                        resolve('An unreadable error occurred.');
                    }
                };
                reader.readAsText(error.response.data);
            });
        }
        return error.response.data.detail || 'An unknown error occurred.';
    }
    return error.message || 'A network error occurred.';
};


// --- Helper Components --- (No changes needed)
const IconUpload = () => ( <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="me-2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" x2="12" y1="3" y2="15" /></svg> );
const IconClipboard = () => ( <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="me-2"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" /><rect x="8" y="2" width="8" height="4" rx="1" ry="1" /></svg> );
const IconCpu = () => ( <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="me-2"><rect x="4" y="4" width="16" height="16" rx="2" ry="2" /><rect x="9" y="9" width="6" height="6" /><line x1="9" y1="1" x2="9" y2="4" /><line x1="15" y1="1" x2="15" y2="4" /><line x1="9" y1="20" x2="9" y2="23" /><line x1="15" y1="20" x2="15" y2="23" /><line x1="20" y1="9" x2="23" y2="9" /><line x1="20" y1="14" x2="23" y2="14" /><line x1="1" y1="9" x2="4" y2="9" /><line x1="1" y1="14" x2="4" y2="14" /></svg> );
const Spinner = () => ( <span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span> );

// --- Modal Components --- (No changes needed)
const RawTextModal = ({ show, onClose, text }) => {
    if (!show) return null;
    return (
        <div className="modal-backdrop" onClick={onClose}>
            <div className="modal-content-custom bg-dark text-light border-secondary" onClick={e => e.stopPropagation()}>
                <div className="modal-header border-secondary"><h5 className="modal-title">Raw Parsed Text</h5><button type="button" className="btn-close btn-close-white" onClick={onClose}></button></div>
                <div className="modal-body-custom"><pre><code>{text}</code></pre></div>
            </div>
        </div>
    );
};

const PdfPreviewModal = ({ show, onClose, url, onDownload }) => {
    if (!show || !url) return null;
    return (
        <div className="modal-backdrop" onClick={onClose}>
            <div className="modal-content-custom bg-dark text-light border-secondary" style={{width: '90%', height: '90vh'}} onClick={e => e.stopPropagation()}>
                <div className="modal-header border-secondary">
                    <h5 className="modal-title">PDF Preview</h5>
                    <div className="ms-auto">
                        <button className="btn btn-success me-2" onClick={onDownload}>Download PDF</button>
                        <button type="button" className="btn-close btn-close-white" onClick={onClose}></button>
                    </div>
                </div>
                <div className="modal-body-custom" style={{ padding: 0 }}>
                    <iframe src={url} style={{ width: '100%', height: '100%', border: 'none' }} title="Resume Preview" />
                </div>
            </div>
        </div>
    );
};

// --- ResumeEditor Component --- (No changes needed)
const ResumeEditor = ({ resumeData, setResumeData }) => {
    const handleFieldChange = (path, value) => {
        setResumeData(prevData => {
            const newData = JSON.parse(JSON.stringify(prevData)); 
            let current = newData;
            for (let i = 0; i < path.length - 1; i++) {
                current = current[path[i]];
            }
            current[path[path.length - 1]] = value;
            return newData;
        });
    };

    const addListItem = (path, newItem) => {
        setResumeData(prevData => {
            const newData = JSON.parse(JSON.stringify(prevData));
            let current = newData;
            for (let i = 0; i < path.length; i++) {
                current = current[path[i]];
            }
            current.push(newItem);
            return newData;
        });
    }

    const removeListItem = (path) => {
        setResumeData(prevData => {
            const newData = JSON.parse(JSON.stringify(prevData));
            let list = newData;
            for (let i = 0; i < path.length - 1; i++) {
                list = list[path[i]];
            }
            const indexToRemove = path[path.length - 1];
            list.splice(indexToRemove, 1);
            return newData;
        });
    }

    if (!resumeData) return null;

    const renderSection = (items, pathPrefix) => (
        items.map((item, index) => (
            <div key={index} className="p-3 border border-secondary rounded mb-3">
                {Object.entries(item).map(([key, value]) => {
                    if (Array.isArray(value)) {
                        return (
                            <div key={key}>
                                <label className="small text-muted text-capitalize">{key}:</label>
                                {value.map((bullet, bulletIndex) => (
                                    <div key={bulletIndex} className="input-group input-group-sm mb-1">
                                        <textarea className="form-control bg-dark text-light border-secondary" value={bullet} onChange={(e) => handleFieldChange([...pathPrefix, index, key, bulletIndex], e.target.value)} rows="2" />
                                        <button className="btn btn-outline-danger" type="button" onClick={() => removeListItem([...pathPrefix, index, key, bulletIndex])}>X</button>
                                    </div>
                                ))}
                                <button className="btn btn-outline-success btn-sm mt-2" onClick={() => addListItem([...pathPrefix, index, key], 'New bullet point...')}>+ Add Bullet</button>
                            </div>
                        )
                    }
                    return (
                        <div key={key} className="mb-2">
                            <label className="small text-muted text-capitalize">{key}</label>
                            <input className="form-control form-control-sm bg-dark text-light border-secondary" value={value || ''} onChange={(e) => handleFieldChange([...pathPrefix, index, key], e.target.value)} />
                        </div>
                    );
                })}
                <div className="text-end mt-2">
                    <button className="btn btn-danger btn-sm" onClick={() => removeListItem([...pathPrefix, index])}>Remove Entry</button>
                </div>
            </div>
        ))
    );

    return (
        <div className="card bg-dark border-secondary shadow-lg mt-4">
            <div className="card-header text-info">
                <h5><IconClipboard /> 2. Edit Parsed Resume Data</h5>
            </div>
            <div className="card-body" style={{ maxHeight: 'calc(100vh - 200px)', overflowY: 'auto' }}>
                <div className="mb-4">
                    <h6>Professional Headline</h6>
                    <input type="text" className="form-control form-control-sm bg-dark text-light border-secondary" value={resumeData.headline || ''} onChange={(e) => handleFieldChange(['headline'], e.target.value)} placeholder="e.g., Senior Software Engineer"/>
                </div>

                {resumeData.contact_info && <div className="mb-4">
                    <h6>Contact Info</h6>
                    {Object.entries(resumeData.contact_info).map(([key, value]) => (
                        <div key={key} className="mb-2 row">
                            <label className="col-sm-3 col-form-label text-muted small text-capitalize">{key}</label>
                            <div className="col-sm-9">
                                <input type="text" className="form-control form-control-sm bg-dark text-light border-secondary" value={value} onChange={(e) => handleFieldChange(['contact_info', key], e.target.value)} />
                            </div>
                        </div>
                    ))}
                </div>}

                {resumeData.summary && <div className="mb-4">
                    <h6>Summary</h6>
                    <textarea className="form-control form-control-sm bg-dark text-light border-secondary" rows="4" value={resumeData.summary} onChange={(e) => handleFieldChange(['summary'], e.target.value)} />
                </div>}

                {resumeData.skills && <div className="mb-4">
                    <h6>Skills</h6>
                    {Object.entries(resumeData.skills).map(([category, skillsList]) => (
                        <div key={category} className="p-3 border border-secondary rounded mb-2">
                            <label className="small text-info text-capitalize">{category.replace(/_/g, ' ')}</label>
                            <textarea 
                                className="form-control form-control-sm bg-dark text-light border-secondary" 
                                rows="3" 
                                value={Array.isArray(skillsList) ? skillsList.join(', ') : ''} 
                                onChange={(e) => handleFieldChange(['skills', category], e.target.value.split(',').map(s => s.trim()))} 
                            />
                            <small className="text-muted">Separate skills with a comma.</small>
                        </div>
                    ))}
                </div>}
                
                {resumeData.experience && <div className="mb-4">
                    <h6>Experience</h6>
                    {renderSection(resumeData.experience, ['experience'])}
                    <button className="btn btn-outline-info btn-sm" onClick={() => addListItem(['experience'], {role: "New Role", company: "New Company", dates: "YYYY - YYYY", duties: []})}>+ Add Experience</button>
                </div>}

                {resumeData.projects && <div className="mb-4">
                    <h6>Projects</h6>
                    {renderSection(resumeData.projects, ['projects'])}
                    <button className="btn btn-outline-info btn-sm" onClick={() => addListItem(['projects'], {name: "New Project", description: []})}>+ Add Project</button>
                </div>}

                {resumeData.education && <div className="mb-4">
                    <h6>Education</h6>
                    {renderSection(resumeData.education, ['education'])}
                    <button className="btn btn-outline-info btn-sm" onClick={() => addListItem(['education'], {degree: "New Degree", university: "New University", dates: "YYYY"})}>+ Add Education</button>
                </div>}
            </div>
        </div>
    );
};


// --- Main App Component ---
function App() {
    const [jobDescription, setJobDescription] = useState('');
    const [companyInfo, setCompanyInfo] = useState('');
    const [resumeFile, setResumeFile] = useState(null);
    const [resumeData, setResumeData] = useState(null);
    const [rawText, setRawText] = useState('');
    const [strategicAnalysis, setStrategicAnalysis] = useState(null);
    const [status, setStatus] = useState({ state: 'idle', message: 'Awaiting new target data...' });
    const [selectedTemplate, setSelectedTemplate] = useState('classic');
    const [isRawTextModalOpen, setIsRawTextModalOpen] = useState(false);
    const [pdfPreviewUrl, setPdfPreviewUrl] = useState(null); 
    const fileInputRef = useRef(null);

    const handleFileChange = (event) => {
        const file = event.target.files[0];
        if (file && (file.type === "application/pdf" || file.type === "application/vnd.openxmlformats-officedocument.wordprocessingml.document")) {
            setResumeFile(file);
            setResumeData(null);
            setStrategicAnalysis(null);
            setRawText('');
            setPdfPreviewUrl(null);
            setStatus({ state: 'ready_to_parse', message: `Loaded: ${file.name}` });
        } else {
            setStatus({ state: 'error', message: 'Invalid file type. Please select a .pdf or .docx file.' });
            setResumeFile(null);
        }
    };

    const handleParseClick = async () => {
        if (!resumeFile) return;
        setStatus({ state: 'parsing', message: 'Engaging parsing engine...' });
        const formData = new FormData();
        formData.append('resume_file', resumeFile);
        try {
            // J.A.R.V.I.S. Update: Using central API client and adding a timeout for better UX.
            const response = await api.post('/parse-resume', formData, { 
                timeout: 30000 // 15 seconds
            });
            const parsedData = response.data.parsed_data;
            if (!parsedData.headline) {
                parsedData.headline = "Professional Title";
            }
            setResumeData(parsedData);
            setRawText(response.data.raw_text);
            setStatus({ state: 'parsed', message: 'Resume parsed. Edit data below.' });
        } catch (error) {
            // J.A.R.V.I.S. Update: Using central error handler.
            const msg = await getErrorMessage(error);
            setStatus({ state: 'error', message: msg });
        }
    };
    
    const handleStrategicAnalysis = async () => {
        if (!jobDescription) return;
        setStatus({ state: 'analyzing', message: 'Engaging intelligence core...' });
        setStrategicAnalysis(null);
        try {
            // J.A.R.V.I.S. Update: Using central API client.
            const response = await api.post('/strategic-analysis', {
                company_info: companyInfo,
                job_description: jobDescription,
            });
            setStrategicAnalysis(response.data);
            if (response.data.extracted_job_title) {
                setResumeData(prevData => ({
                    ...prevData,
                    headline: response.data.extracted_job_title
                }));
            }
            setStatus({ state: 'analyzed', message: 'Strategic analysis complete.' });
        } catch (error) {
            // J.A.R.V.I.S. Update: Using central error handler.
            const msg = await getErrorMessage(error);
            setStatus({ state: 'error', message: msg });
        }
    };

    const handlePdfGeneration = async (isAtsOptimized) => {
        if (!resumeData) return;
        const statusState = isAtsOptimized ? 'generating_ats' : 'generating_human';
        const statusMessage = isAtsOptimized ? 'Building ATS-optimized resume...' : 'Forging human-readable PDF...';
        setStatus({ state: statusState, message: statusMessage });
        try {
            const payload = {
                resume_data: resumeData,
                job_description: isAtsOptimized ? jobDescription : "",
                template_name: selectedTemplate
            };
            // J.A.R.V.I.S. Update: Using central API client.
            const response = await api.post('/build-ats-resume', payload, { responseType: 'blob' });
            const file = new Blob([response.data], { type: 'application/pdf' });
            const fileURL = URL.createObjectURL(file);
            setPdfPreviewUrl(fileURL); 
            setStatus({ state: 'preview', message: 'PDF forged. Preview ready.' });
        } catch (error) {
            // J.A.R.V.I.S. Update: Using central error handler.
            const msg = await getErrorMessage(error);
            setStatus({ state: 'error', message: msg });
        }
    };

    const handleDownload = () => {
        if(!pdfPreviewUrl) return;
        const link = document.createElement('a');
        link.href = pdfPreviewUrl;
        
        // J.A.R.V.I.S. Update: Sanitize filename to prevent errors.
        const name = resumeData?.contact_info?.name?.replace(/[^a-z0-9_ -]/gi, '_') || 'Vanguard';
        const fileName = `${name}_${selectedTemplate}_Resume.pdf`;
        
        link.setAttribute('download', fileName);
        document.body.appendChild(link);
        link.click();
        link.parentNode.removeChild(link);
    };

    // The entire JSX structure for the App component remains the same.
    // All changes were made to the logic functions above.
    return (
        <>
            <style>{`.modal-backdrop { position: fixed; top: 0; left: 0; right: 0; bottom: 0; background-color: rgba(0, 0, 0, 0.7); display: flex; align-items: center; justify-content: center; z-index: 1050; } .modal-content-custom { width: 80%; max-width: 800px; height: 80vh; display: flex; flex-direction: column; } .modal-body-custom { overflow-y: auto; padding: 1rem; flex-grow: 1; } .modal-body-custom pre { white-space: pre-wrap; word-wrap: break-word; }`}</style>
            <div className="container-fluid bg-dark text-light py-5">
                <div className="container">
                    <header className="text-center mb-5">
                        <h1 className="display-4 fw-bold text-info">VANGUARD</h1>
                        <p className="lead text-muted">AI-Powered Application Command Center</p>
                    </header>
                    <main className="row g-4">
                        <div className="col-lg-5">
                            <div className="card bg-dark border-secondary shadow-lg mb-4">
                                <div className="card-body">
                                    <h5 className="card-title d-flex align-items-center text-info"><IconUpload /> 1. Upload Master Resume</h5>
                                    <input type="file" className="form-control bg-dark text-light border-secondary" accept=".pdf,.docx" ref={fileInputRef} onChange={handleFileChange} />
                                    <div className="d-grid mt-3">
                                        <button className="btn btn-secondary d-flex align-items-center justify-content-center" onClick={handleParseClick} disabled={!resumeFile || status.state === 'parsing'}>
                                        {status.state === 'parsing' ? <><Spinner /> Parsing...</> : <><IconClipboard /> Parse Resume</>}
                                        </button>
                                    </div>
                                    {rawText && (
                                        <div className="d-grid mt-2">
                                            <button className="btn btn-outline-secondary btn-sm" onClick={() => setIsRawTextModalOpen(true)}>
                                                View Raw Parsed Text
                                            </button>
                                        </div>
                                    )}
                                </div>
                            </div>
                            {resumeData && <ResumeEditor resumeData={resumeData} setResumeData={setResumeData} />}
                        </div>
                        <div className="col-lg-7">
                            <div className={`card bg-dark border-secondary shadow-lg ${!resumeData ? 'opacity-50' : ''}`}>
                                <div className="card-body">
                                    <h5 className="card-title d-flex align-items-center text-info"><IconCpu /> 3. Provide Target Intel & Forge</h5>
                                    
                                    <div className="mb-3">
                                        <label htmlFor="companyInfo" className="form-label small text-muted">Company Info (Optional: "About Us" page content)</label>
                                        <textarea className="form-control bg-dark text-light border-secondary" id="companyInfo" rows="4" placeholder="Paste company info here..." value={companyInfo} onChange={(e) => setCompanyInfo(e.target.value)} disabled={!resumeData}></textarea>
                                    </div>

                                    <div className="mb-3">
                                        <label htmlFor="jobDescription" className="form-label small text-muted">Job Description</label>
                                        <textarea className="form-control bg-dark text-light border-secondary" id="jobDescription" rows="8" placeholder={resumeData ? "Paste the full job description here..." : "Parse your resume first..."} value={jobDescription} onChange={(e) => setJobDescription(e.target.value)} disabled={!resumeData}></textarea>
                                    </div>
                                    
                                    <div className="d-grid">
                                        <button className="btn btn-info" onClick={handleStrategicAnalysis} disabled={!resumeData || !jobDescription || status.state === 'analyzing'}>
                                            {status.state === 'analyzing' ? <><Spinner /> Analyzing...</> : 'Run Strategic Analysis'}
                                        </button>
                                    </div>

                                    {strategicAnalysis && (
                                        <div className="p-3 my-3 border border-secondary rounded">
                                            <h6>Strategic Intel:</h6>
                                            <p className="mb-1 small"><strong className="text-info">Culture:</strong> {strategicAnalysis.inferred_culture}</p>
                                            <p className="mb-1 small"><strong className="text-info">Problem to Solve:</strong> {strategicAnalysis.business_problem}</p>
                                            <p className="mb-0 small"><strong className="text-info">True Seniority:</strong> {strategicAnalysis.true_seniority}</p>
                                        </div>
                                    )}

                                    <div className="text-center p-3 border-top border-bottom border-secondary my-3">
                                        <p className={`fst-italic ${status.state === 'error' ? 'text-danger' : 'text-muted'}`}>{status.message}</p>
                                    </div>
                                    
                                    <div className="mb-3">
                                        <label htmlFor="templateSelect" className="form-label small text-muted">Select Template Style</label>
                                        <select 
                                            id="templateSelect" 
                                            className="form-select bg-dark text-light border-secondary" 
                                            value={selectedTemplate} 
                                            onChange={(e) => setSelectedTemplate(e.target.value)}
                                            disabled={!resumeData}
                                        >
                                            <option value="classic">Classic</option>
                                            <option value="modern">Modern</option>
                                        </select>
                                    </div>
                                    
                                    <div className="d-grid gap-2">
                                        <button className="btn btn-primary" onClick={() => handlePdfGeneration(true)} disabled={!resumeData || !jobDescription || status.state.startsWith('generating')}>
                                            {status.state === 'generating_ats' ? <><Spinner /> Building...</> : 'Build ATS-Optimized PDF'}
                                        </button>
                                        <button className="btn btn-outline-success" onClick={() => handlePdfGeneration(false)} disabled={!resumeData || status.state.startsWith('generating')}>
                                            {status.state === 'generating_human' ? <><Spinner /> Forging...</> : 'Preview Human-Readable PDF'}
                                        </button>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </main>
                </div>
            </div>
            <RawTextModal show={isRawTextModalOpen} onClose={() => setIsRawTextModalOpen(false)} text={rawText} />
            <PdfPreviewModal show={!!pdfPreviewUrl} onClose={() => setPdfPreviewUrl(null)} url={pdfPreviewUrl} onDownload={handleDownload} />
        </>
    );
}

export default App;