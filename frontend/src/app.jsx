import React, { createContext, useContext, useEffect, useState } from "react";
import {
    BrowserRouter,
    Link,
    NavLink,
    Navigate,
    Route,
    Routes,
    useLocation,
    useNavigate,
    useParams
} from "react-router-dom";
import { api } from "./api";

const AuthContext = createContext(null);
const PAGE_SIZE = 6;

function readUserId(token) {
    try {
        const payload = JSON.parse(
            window.atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))
        );
        const userId = Number(payload.sub);
        return Number.isInteger(userId) && userId > 0 ? userId : null;
    } catch {
        return null;
    }
}

function AuthProvider({ children }) {
    const [token, setToken] = useState(() => localStorage.getItem("access_token") || "");
    const userId = token ? readUserId(token) : null;

    function signIn(accessToken) {
        localStorage.setItem("access_token", accessToken);
        setToken(accessToken);
    }

    function signOut() {
        localStorage.removeItem("access_token");
        setToken("");
    }

    return (
        <AuthContext.Provider value={{ token, userId, signIn, signOut }}>
            {children}
        </AuthContext.Provider>
    );
}

function useAuth() {
    return useContext(AuthContext);
}

function ProtectedRoute({ children }) {
    const { token } = useAuth();
    return token ? children : <Navigate to="/login" replace />;
}

function SiteLayout() {
    const { token, signOut } = useAuth();
    const navigate = useNavigate();

    function logout() {
        signOut();
        navigate("/");
    }

    return (
        <>
            <header className="site-header">
                <div className="container header-content">
                    <Link className="brand" to="/" aria-label="Ink & Ideas home">
                        <span className="brand-mark">i.</span>
                        <span>ink & ideas</span>
                    </Link>
                    <nav className="navbar" aria-label="Main navigation">
                        <NavLink to="/" end>Discover</NavLink>
                        {token && <NavLink to="/dashboard">My writing</NavLink>}
                        {token && <Link className="nav-write" to="/write">Write a story <span>↗</span></Link>}
                        {!token ? (
                            <>
                                <NavLink to="/login">Log in</NavLink>
                                <Link className="nav-join" to="/register">Get started <span>↗</span></Link>
                            </>
                        ) : (
                            <button className="nav-logout" onClick={logout}>Log out</button>
                        )}
                    </nav>
                </div>
            </header>
            <main className="container page-main">
                <Routes>
                    <Route path="/" element={<HomePage />} />
                    <Route path="/articles/:slug" element={<ArticlePage />} />
                    <Route path="/authors/:authorId" element={<AuthorPage />} />
                    <Route path="/login" element={<AuthPage mode="login" />} />
                    <Route path="/register" element={<AuthPage mode="register" />} />
                    <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
                    <Route path="/write" element={<ProtectedRoute><EditorPage /></ProtectedRoute>} />
                    <Route path="/write/:postId/edit" element={<ProtectedRoute><EditorPage /></ProtectedRoute>} />
                    <Route path="*" element={<NotFoundPage />} />
                </Routes>
            </main>
            <footer className="site-footer">
                <div className="container footer-content">
                    <Link className="brand footer-brand" to="/"><span className="brand-mark">i.</span><span>ink & ideas</span></Link>
                    <p>A little room for big ideas.</p>
                    <span>© {new Date().getFullYear()} Ink & Ideas</span>
                </div>
            </footer>
        </>
    );
}

function App() {
    return (
        <BrowserRouter>
            <AuthProvider>
                <SiteLayout />
            </AuthProvider>
        </BrowserRouter>
    );
}

function Alert({ message, type = "error" }) {
    if (!message) return null;
    return <p className={`alert alert-${type}`} role={type === "error" ? "alert" : "status"}>{message}</p>;
}

function Loading({ label = "Loading..." }) {
    return <div className="loading-state" role="status"><span className="spinner" />{label}</div>;
}

function EmptyState({ title, children, action }) {
    return (
        <div className="empty-state">
            <span className="empty-icon" aria-hidden="true">✳</span>
            <h2>{title}</h2>
            {children && <p>{children}</p>}
            {action}
        </div>
    );
}

function formatDate(value) {
    if (!value) return "Recently";
    return new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" })
        .format(new Date(value));
}

function ArticleCard({ post }) {
    const excerpt = post.content?.replace(/\s+/g, " ").trim() || "";
    return (
        <article className="article-card">
            <div className="card-topline">
                <span className="eyebrow">{formatDate(post.published_at)}</span>
                <span className="read-time">{Math.max(1, Math.ceil(excerpt.split(/\s+/).length / 220))} min read</span>
            </div>
            <h2><Link to={`/articles/${post.slug}`}>{post.title}</Link></h2>
            <p className="card-excerpt">{excerpt.slice(0, 170)}{excerpt.length > 170 ? "…" : ""}</p>
            <div className="tags">
                {post.tags?.map((tag) => <span className="tag" key={tag.id}>{tag.name}</span>)}
            </div>
            <div className="card-footer">
                <Link className="author-link" to={`/authors/${post.author_id}`}>
                    <span className="avatar">{String(post.author_id).slice(-2)}</span>
                    <span>{post.author?.name || `Author #${post.author_id}`}</span>
                </Link>
                <Link className="read-link" to={`/articles/${post.slug}`} aria-label={`Read ${post.title}`}>Read story <span>↗</span></Link>
            </div>
        </article>
    );
}

function HomePage() {
    const [posts, setPosts] = useState([]);
    const [page, setPage] = useState(0);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [activeTag, setActiveTag] = useState("");

    async function loadPosts(nextPage = page) {
        setLoading(true);
        setError("");
        try {
            const result = await api(`/posts?offset=${nextPage * PAGE_SIZE}&limit=${PAGE_SIZE}`);
            setPosts(result);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        loadPosts(page);
    }, [page]);

    const tags = [...new Set(posts.flatMap((post) => post.tags?.map((tag) => tag.name) || []))];
    const visiblePosts = activeTag ? posts.filter((post) => post.tags?.some((tag) => tag.name === activeTag)) : posts;

    return (
        <div className="home-page">
            <section className="hero">
                <div className="hero-copy">
                    <span className="eyebrow hero-eyebrow"><span className="live-dot" /> A publication for curious minds</span>
                    <h1>Ideas worth<br /><em>spending time with.</em></h1>
                    <p>Thoughtful stories on creativity, technology, and the little things that make life interesting.</p>
                    <a className="text-link" href="#latest">Explore the latest <span>↓</span></a>
                </div>
                <div className="hero-art" aria-hidden="true">
                    <div className="hero-shape hero-shape-one" />
                    <div className="hero-shape hero-shape-two" />
                    <div className="hero-sun" />
                    <span className="hero-art-note">GOOD<br />THINGS<br /><i>TAKE</i><br />THOUGHT</span>
                    <span className="hero-art-caption">Vol. 01 — The art of noticing</span>
                </div>
                <div className="hero-index"><span>01</span><span className="index-line" /><span>04</span></div>
            </section>

            <section id="latest" className="latest-section">
                <div className="section-heading">
                    <div><span className="eyebrow">From the journal</span><h2>Latest stories<span className="heading-period">.</span></h2></div>
                    <p>Fresh perspectives, delivered without the noise.</p>
                </div>
                {tags.length > 0 && (
                    <div className="tag-filters" aria-label="Filter stories by tag">
                        <button className={!activeTag ? "filter-chip selected" : "filter-chip"} onClick={() => setActiveTag("")}>All stories</button>
                        {tags.map((tag) => (
                            <button key={tag} className={activeTag === tag ? "filter-chip selected" : "filter-chip"} onClick={() => setActiveTag(tag)}>{tag}</button>
                        ))}
                    </div>
                )}
                {loading ? <Loading label="Finding good reads..." /> : error ? (
                    <>
                        <Alert message={error} />
                        <div className="error-retry"><button className="btn btn-outline" onClick={() => loadPosts(page)}>Try again</button></div>
                    </>
                ) : visiblePosts.length ? (
                    <>
                        <div className="articles-grid">{visiblePosts.map((post) => <ArticleCard key={post.id} post={post} />)}</div>
                        {!activeTag && (
                            <div className="pagination">
                                <button className="btn btn-outline" onClick={() => setPage(page - 1)} disabled={page === 0}>← Previous</button>
                                <span>Page {page + 1}</span>
                                <button className="btn btn-outline" onClick={() => setPage(page + 1)} disabled={posts.length < PAGE_SIZE}>Next page →</button>
                            </div>
                        )}
                    </>
                ) : (
                    <EmptyState title={activeTag ? "No stories with this tag yet" : "A blank page, for now"}>
                        {activeTag ? "Try another topic or browse all stories." : "Check back soon for something worth reading."}
                        {activeTag && <button className="btn btn-outline empty-action" onClick={() => setActiveTag("")}>Show all stories</button>}
                    </EmptyState>
                )}
            </section>
            <section className="newsletter-band">
                <div><span className="eyebrow">A note from us</span><h2>Make room for a good read.</h2></div>
                <p>No inbox clutter. Just thoughtful writing, whenever there’s something worth sharing.</p>
                <a className="text-link" href="#latest">Start reading <span>↗</span></a>
            </section>
        </div>
    );
}

function ArticlePage() {
    const { slug } = useParams();
    const { token, userId } = useAuth();
    const [post, setPost] = useState(null);
    const [comments, setComments] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [commentText, setCommentText] = useState("");
    const [editingId, setEditingId] = useState(null);
    const [editingText, setEditingText] = useState("");
    const [saving, setSaving] = useState(false);
    const [notice, setNotice] = useState("");
    const [noticeIsSuccess, setNoticeIsSuccess] = useState(false);

    async function loadArticle() {
        setLoading(true);
        setError("");
        try {
            const article = await api(`/posts/${encodeURIComponent(slug)}`);
            const articleComments = await api(`/posts/${article.id}/comments?offset=0&limit=50`);
            setPost(article);
            setComments(articleComments);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        loadArticle();
    }, [slug]);

    async function addComment(event) {
        event.preventDefault();
        setSaving(true);
        setNotice("");
        setNoticeIsSuccess(false);
        try {
            const created = await api(`/posts/${post.id}/comments`, {
                method: "POST", token, body: { content: commentText.trim() }
            });
            setComments((current) => [...current, created]);
            setCommentText("");
            setNotice("Your comment has been added.");
            setNoticeIsSuccess(true);
        } catch (err) {
            setNotice(err.message);
        } finally {
            setSaving(false);
        }
    }

    async function saveComment(commentId) {
        setSaving(true);
        setNotice("");
        setNoticeIsSuccess(false);
        try {
            const updated = await api(`/comments/${commentId}`, {
                method: "PATCH", token, body: { content: editingText.trim() }
            });
            setComments((current) => current.map((comment) => comment.id === commentId ? updated : comment));
            setEditingId(null);
            setNotice("Your comment has been updated.");
            setNoticeIsSuccess(true);
        } catch (err) {
            setNotice(err.message);
        } finally {
            setSaving(false);
        }
    }

    async function deleteComment(commentId) {
        if (!window.confirm("Delete this comment?")) return;
        setSaving(true);
        setNotice("");
        setNoticeIsSuccess(false);
        try {
            await api(`/comments/${commentId}`, { method: "DELETE", token });
            setComments((current) => current.filter((comment) => comment.id !== commentId));
            setNotice("Comment deleted.");
            setNoticeIsSuccess(true);
        } catch (err) {
            setNotice(err.message);
        } finally {
            setSaving(false);
        }
    }

    if (loading) return <Loading label="Opening the story..." />;
    if (error) return <div className="error-page"><Alert message={error} /><Link className="text-link" to="/">← Back to stories</Link></div>;

    return (
        <article className="article-page">
            <Link className="back-link" to="/">← All stories</Link>
            <header className="article-header">
                <div className="tags">{post.tags?.map((tag) => <span className="tag" key={tag.id}>{tag.name}</span>)}</div>
                <h1>{post.title}</h1>
                <p className="article-deck">{post.content.split(/\s+/).slice(0, 22).join(" ")}{post.content.split(/\s+/).length > 22 ? "…" : ""}</p>
                <div className="article-byline">
                    <Link className="author-link" to={`/authors/${post.author_id}`}>
                        <span className="avatar avatar-large">{String(post.author_id).slice(-2)}</span>
                        <span><strong>{post.author?.name || `Author #${post.author_id}`}</strong><small>Contributor</small></span>
                    </Link>
                    <span className="byline-date">{formatDate(post.published_at)} <i>·</i> {Math.max(1, Math.ceil(post.content.split(/\s+/).length / 220))} min read</span>
                </div>
            </header>
            <div className="article-rule" />
            <div className="article-content">{post.content}</div>
            <div className="article-endmark">✳</div>
            <section className="comments-section">
                <div className="section-heading comments-heading"><div><span className="eyebrow">Join the conversation</span><h2>Comments <span className="comment-count">{comments.length}</span></h2></div></div>
                <Alert message={notice} type={noticeIsSuccess ? "success" : "error"} />
                {token ? (
                    <form className="comment-form" onSubmit={addComment}>
                        <label htmlFor="comment-content">Add your perspective</label>
                        <textarea id="comment-content" value={commentText} onChange={(event) => setCommentText(event.target.value)} maxLength={5000} required placeholder="Keep it kind and thoughtful..." />
                        <div className="form-actions"><span>{commentText.length}/5000</span><button className="btn btn-dark" disabled={saving || !commentText.trim()}>{saving ? "Posting..." : "Post comment ↗"}</button></div>
                    </form>
                ) : (
                    <div className="comment-signin">Have a thought to share? <Link to="/login">Log in</Link> to join the conversation.</div>
                )}
                <div className="comment-list">
                    {comments.length === 0 ? <p className="text-muted comment-empty">No comments yet. Be the first to share a thought.</p> : comments.map((comment) => (
                        <div className="comment-card" key={comment.id}>
                            <div className="comment-avatar">{String(comment.user_id).slice(-2)}</div>
                            <div className="comment-body">
                                <div className="comment-meta"><strong>Reader #{comment.user_id}</strong><span>{formatDate(comment.created_at)}</span></div>
                                {editingId === comment.id ? (
                                    <div className="comment-edit">
                                        <textarea value={editingText} maxLength={5000} onChange={(event) => setEditingText(event.target.value)} />
                                        <div className="form-actions"><button className="text-button" type="button" onClick={() => setEditingId(null)}>Cancel</button><button className="btn btn-small btn-dark" disabled={saving || !editingText.trim()} onClick={() => saveComment(comment.id)}>Save</button></div>
                                    </div>
                                ) : <p>{comment.content}</p>}
                                {userId === comment.user_id && editingId !== comment.id && (
                                    <div className="comment-actions">
                                        <button className="text-button" onClick={() => { setEditingId(comment.id); setEditingText(comment.content); }}>Edit</button>
                                        <button className="text-button text-danger" onClick={() => deleteComment(comment.id)} disabled={saving}>Delete</button>
                                    </div>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
            </section>
        </article>
    );
}

function AuthPage({ mode }) {
    const isRegister = mode === "register";
    const { token, signIn } = useAuth();
    const navigate = useNavigate();
    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    if (token) return <Navigate to="/dashboard" replace />;

    async function submit(event) {
        event.preventDefault();
        setError("");
        if (isRegister && password !== confirmPassword) {
            setError("Your passwords do not match.");
            return;
        }
        setLoading(true);
        try {
            if (isRegister) {
                await api("/auth/register", {
                    method: "POST",
                    body: { name: name.trim(), email: email.trim(), password }
                });
            }
            const result = await api("/auth/login", {
                method: "POST",
                body: { email: email.trim(), password }
            });
            signIn(result.access_token);
            navigate("/dashboard", { replace: true });
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="auth-layout">
            <div className="auth-aside">
                <span className="eyebrow">Ink & Ideas / {isRegister ? "Join us" : "Welcome back"}</span>
                <h1>{isRegister ? <>Your next idea<br /><em>starts here.</em></> : <>Good to<br /><em>see you again.</em></>}</h1>
                <p>{isRegister ? "Create a space for your stories, notes, and beautifully unfinished thoughts." : "Pick up where you left off. Your writing desk is waiting."}</p>
                <div className="aside-stamp">WRITE<br /><i>WHAT</i><br />MATTERS</div>
            </div>
            <section className="auth-card">
                <span className="eyebrow">{isRegister ? "Create your account" : "Your writing desk"}</span>
                <h2>{isRegister ? "Come on in." : "Welcome back."}</h2>
                <p className="auth-subtitle">{isRegister ? "A few details and you're ready to go." : "Sign in to continue to your account."}</p>
                <Alert message={error} />
                <form onSubmit={submit}>
                    {isRegister && <div className="form-group"><label htmlFor="name">Your name</label><input id="name" autoComplete="name" value={name} onChange={(event) => setName(event.target.value)} minLength={2} maxLength={100} required placeholder="How should we call you?" /></div>}
                    <div className="form-group"><label htmlFor="email">Email address</label><input id="email" type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} required placeholder="you@example.com" /></div>
                    <div className="form-group"><label htmlFor="password">Password</label><input id="password" type="password" autoComplete={isRegister ? "new-password" : "current-password"} value={password} onChange={(event) => setPassword(event.target.value)} minLength={isRegister ? 8 : undefined} maxLength={128} required placeholder={isRegister ? "At least 8 characters" : "Your password"} /></div>
                    {isRegister && <div className="form-group"><label htmlFor="confirm-password">Confirm password</label><input id="confirm-password" type="password" autoComplete="new-password" value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} minLength={8} required placeholder="Type it once more" /></div>}
                    <button className="btn btn-dark btn-block auth-submit" disabled={loading}>{loading ? "One moment..." : isRegister ? "Create account ↗" : "Log in ↗"}</button>
                </form>
                <p className="auth-switch">{isRegister ? "Already have a little space here?" : "New around here?"} <Link to={isRegister ? "/login" : "/register"}>{isRegister ? "Log in" : "Create an account"}</Link></p>
                <p className="auth-fineprint">By continuing, you agree to keep this a kind and curious corner of the internet.</p>
            </section>
        </div>
    );
}

function DashboardPage() {
    const { token } = useAuth();
    const navigate = useNavigate();
    const location = useLocation();
    const [posts, setPosts] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [notice, setNotice] = useState(() => location.state?.notice || "");
    const [busyId, setBusyId] = useState(null);

    async function loadPosts() {
        setLoading(true);
        setError("");
        try {
            setPosts(await api("/me/posts?offset=0&limit=100", { token }));
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        loadPosts();
    }, []);

    async function changeStatus(post) {
        const action = post.status === "published" ? "unpublish" : "publish";
        setBusyId(post.id);
        setError("");
        setNotice("");
        try {
            await api(`/posts/${post.id}/${action}`, { method: "PATCH", token });
            setNotice(action === "publish" ? "Your story is now published." : "Your story has been moved back to drafts.");
            await loadPosts();
        } catch (err) {
            setError(err.message);
        } finally {
            setBusyId(null);
        }
    }

    async function deletePost(post) {
        if (!window.confirm(`Delete “${post.title}”? This cannot be undone.`)) return;
        setBusyId(post.id);
        setError("");
        setNotice("");
        try {
            await api(`/posts/${post.id}`, { method: "DELETE", token });
            setNotice("Story deleted.");
            await loadPosts();
        } catch (err) {
            setError(err.message);
        } finally {
            setBusyId(null);
        }
    }

    return (
        <section className="dashboard-page">
            <div className="dashboard-heading">
                <div><span className="eyebrow">Your corner of the journal</span><h1>My writing<span className="heading-period">.</span></h1><p>Every first draft is a small act of courage.</p></div>
                <Link className="btn btn-dark" to="/write">＋ New story</Link>
            </div>
            {notice && <Alert message={notice} type="success" />}
            {loading ? <Loading label="Gathering your stories..." /> : error ? (
                <div className="error-panel"><Alert message={error} /><button className="btn btn-outline" onClick={loadPosts}>Try again</button></div>
            ) : posts.length === 0 ? (
                <EmptyState title="Your first story is waiting">
                    Start with a sentence, a question, or a thought you can't quite shake.
                    <Link className="btn btn-dark empty-action" to="/write">Write a story ↗</Link>
                </EmptyState>
            ) : (
                <div className="dashboard-table-wrap">
                    <div className="dashboard-table-head"><span>Story</span><span>Status</span><span>Last updated</span><span>Actions</span></div>
                    {posts.map((post) => (
                        <div className="dashboard-row" key={post.id}>
                            <div className="dashboard-story"><Link to={post.status === "published" ? `/articles/${post.slug}` : `/write/${post.id}/edit`}>{post.title}</Link><span>{post.tags?.map((tag) => tag.name).join(" · ") || "No tags yet"}</span></div>
                            <span className={`status status-${post.status}`}>{post.status === "published" ? "Published" : "Draft"}</span>
                            <span className="dashboard-date">{formatDate(post.published_at)}</span>
                            <div className="row-actions">
                                <button className="text-button" onClick={() => navigate(`/write/${post.id}/edit`)} disabled={busyId === post.id}>Edit</button>
                                <button className="text-button" onClick={() => changeStatus(post)} disabled={busyId === post.id}>{busyId === post.id ? "Saving..." : post.status === "published" ? "Unpublish" : "Publish"}</button>
                                <button className="text-button text-danger" onClick={() => deletePost(post)} disabled={busyId === post.id}>Delete</button>
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </section>
    );
}

function EditorPage() {
    const { postId } = useParams();
    const { token } = useAuth();
    const navigate = useNavigate();
    const [title, setTitle] = useState("");
    const [content, setContent] = useState("");
    const [tags, setTags] = useState("");
    const [loading, setLoading] = useState(Boolean(postId));
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState("");

    useEffect(() => {
        if (!postId) return;
        api("/me/posts?offset=0&limit=100", { token })
            .then((posts) => {
                const post = posts.find((item) => item.id === Number(postId));
                if (!post) throw new Error("That story could not be found in your writing.");
                setTitle(post.title);
                setContent(post.content);
                setTags(post.tags?.map((tag) => tag.name).join(", ") || "");
            })
            .catch((err) => setError(err.message))
            .finally(() => setLoading(false));
    }, [postId, token]);

    async function save(event) {
        event.preventDefault();
        const cleanTitle = title.trim();
        const cleanContent = content.trim();
        if (cleanTitle.length < 3) {
            setError("A title needs at least 3 characters.");
            return;
        }
        if (!cleanContent) {
            setError("Add a few words before saving your story.");
            return;
        }
        setSaving(true);
        setError("");
        const body = {
            title: cleanTitle,
            content: cleanContent,
            tags: tags.split(",").map((tag) => tag.trim()).filter(Boolean)
        };
        try {
            if (postId) {
                await api(`/posts/${postId}`, { method: "PATCH", token, body });
            } else {
                await api("/posts", { method: "POST", token, body });
            }
            navigate("/dashboard", { state: { notice: "Draft saved. Keep shaping it or publish when it feels ready." } });
        } catch (err) {
            setError(err.message);
        } finally {
            setSaving(false);
        }
    }

    if (loading) return <Loading label="Opening your draft..." />;

    return (
        <section className="editor-page">
            <Link className="back-link" to="/dashboard">← Back to my writing</Link>
            <div className="editor-heading"><span className="eyebrow">The first draft is allowed to be a draft</span><h1>{postId ? "Shape the story." : "Start with a thought."}</h1><p>Take your time. You can always edit or publish later.</p></div>
            <Alert message={error} />
            <form className="editor-form" onSubmit={save}>
                <label htmlFor="post-title">Story title</label>
                <input id="post-title" className="title-input" value={title} onChange={(event) => setTitle(event.target.value)} maxLength={200} minLength={3} required placeholder="A title will find its way..." />
                <label htmlFor="post-content">Your story</label>
                <textarea id="post-content" className="story-input" value={content} onChange={(event) => setContent(event.target.value)} required placeholder="Begin anywhere. Follow the thought." />
                <label htmlFor="post-tags">Topics <span className="label-note">Separate with commas</span></label>
                <input id="post-tags" value={tags} onChange={(event) => setTags(event.target.value)} placeholder="creativity, design, everyday life" />
                <div className="editor-footer"><span>Your story is saved as a draft until you choose to publish it.</span><div><Link className="btn btn-outline" to="/dashboard">Cancel</Link><button className="btn btn-dark" disabled={saving}>{saving ? "Saving..." : "Save draft ↗"}</button></div></div>
            </form>
        </section>
    );
}

function AuthorPage() {
    const { authorId } = useParams();
    const [posts, setPosts] = useState([]);
    const [author, setAuthor] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    async function loadPosts() {
        setLoading(true);
        setError("");
        try {
            const [profile, authoredPosts] = await Promise.all([
                api(`/users/${authorId}`),
                api(`/users/${authorId}/posts?offset=0&limit=100`)
            ]);
            setAuthor(profile);
            setPosts(authoredPosts);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }

    useEffect(() => {
        loadPosts();
    }, [authorId]);

    return (
        <section className="author-page">
            <div className="author-profile">
                <span className="avatar author-avatar">{String(authorId).slice(-2)}</span>
                <span className="eyebrow">Contributor</span>
                <h1>{author?.name || `Author #${authorId}`}<span className="heading-period">.</span></h1>
                <p>Thoughtful stories, shared one idea at a time.</p>
                <span className="author-count">{posts.length} {posts.length === 1 ? "published story" : "published stories"}</span>
            </div>
            <div className="section-heading author-stories-heading"><div><span className="eyebrow">On the journal</span><h2>Stories by this author</h2></div></div>
            {loading ? <Loading label="Finding their stories..." /> : error ? (
                <div className="error-panel"><Alert message={error} /><button className="btn btn-outline" onClick={loadPosts}>Try again</button></div>
            ) : posts.length ? <div className="articles-grid">{posts.map((post) => <ArticleCard key={post.id} post={post} />)}</div> : <EmptyState title="No published stories yet">When this author shares a story, it will find a home here.</EmptyState>}
        </section>
    );
}

function NotFoundPage() {
    return (
        <EmptyState title="This page wandered off">
            It may have moved, or maybe it never existed. Either way, there are stories to read.
            <Link className="btn btn-dark empty-action" to="/">Back to the journal</Link>
        </EmptyState>
    );
}

export default App;
