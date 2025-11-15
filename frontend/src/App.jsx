import React, { useState, createContext, useContext, useEffect, useRef } from 'react';
import { LogOut, Menu, MessageSquare, Plus, Settings, User, X, Users, Code, Loader2, Send } from 'lucide-react';

// --- 0. CONSTANTS ---
const API_URL = "http://localhost:8000/api"; // Points to the FastAPI service

// --- 1. AUTH CONTEXT ---
// Manages the user's login state and token
const AuthContext = createContext({
  isAuthenticated: false,
  user: null, 
  token: null,
  login: () => {}, // Corrected line
  logout: () => {},
  isAuthReady: false,
});

const AuthProvider = ({ children }) => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [user, setUser] = useState(null); 
  const [token, setToken] = useState(null);
  const [isAuthReady, setIsAuthReady] = useState(false);
  
  // On initial load, check local storage for an existing token
  useEffect(() => {
    const storedToken = localStorage.getItem('pocketllm_token');
    const storedUser = localStorage.getItem('pocketllm_user');
    
    if (storedToken && storedUser) {
        // We have a token. Let's verify it by fetching /me
        fetch(`${API_URL}/auth/me`, {
            headers: { Authorization: `Bearer ${storedToken}` }
        })
        .then(res => {
            if (res.ok) {
                // Token is valid! Log the user in.
                const parsedUser = JSON.parse(storedUser);
                setIsAuthenticated(true);
                setUser(parsedUser);
                setToken(storedToken);
            } else {
                // Token is expired or invalid
                localStorage.removeItem('pocketllm_token');
                localStorage.removeItem('pocketllm_user');
            }
        })
        .finally(() => {
            setIsAuthReady(true);
        });
    } else {
        // No token, just mark as ready
        setIsAuthReady(true);
    }
  }, []);

  const login = (tokenData, userData) => {
    localStorage.setItem('pocketllm_token', tokenData.access_token);
    localStorage.setItem('pocketllm_user', JSON.stringify(userData));
    setToken(tokenData.access_token);
    setUser(userData);
    setIsAuthenticated(true);
  };

  const logout = () => {
    localStorage.removeItem('pocketllm_token');
    localStorage.removeItem('pocketllm_user');
    setIsAuthenticated(false);
    setUser(null);
    setToken(null);
  };

  return (
    <AuthContext.Provider value={{ isAuthenticated, user, token, login, logout, isAuthReady }}>
      {children}
    </AuthContext.Provider>
  );
};

// --- 2. CORE UI COMPONENTS ---

const Message = ({ message }) => {
  const isUser = message.role === 'user';
  return (
    <div className={`flex w-full ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div className={`p-4 rounded-xl max-w-3xl mb-4 shadow-md ${
        isUser
          ? 'bg-blue-600 text-white rounded-br-none'
          : 'bg-gray-100 text-gray-800 rounded-tl-none'
      }`}>
        <div className="font-semibold mb-1 text-xs opacity-70">
          {isUser ? 'You' : 'PocketLLM'}
        </div>
        {/* We use whitespace-pre-wrap to respect newlines and code formatting */}
        <p className="whitespace-pre-wrap">{message.content}</p>
      </div>
    </div>
  );
};

const Sidebar = ({ isSidebarOpen, toggleSidebar, setPage, conversations, loadConversation }) => {
  const { user, logout } = useContext(AuthContext);

  const navItems = [
    { name: 'Admin Dashboard', icon: Users, role: 'admin', page: 'admin' },
    { name: 'Developer Console', icon: Code, role: 'developer', page: 'developer' },
    // { name: 'Settings', icon: Settings, role: 'user', page: 'settings' },
  ];

  return (
    <div className={`fixed inset-y-0 left-0 transform ${
      isSidebarOpen ? 'translate-x-0' : '-translate-x-full'
    } lg:translate-x-0 transition-transform duration-300 ease-in-out w-64 bg-gray-900 text-white flex flex-col z-50`}>
      <div className="p-4 flex justify-between items-center border-b border-gray-800">
        <h1 className="text-xl font-bold">PocketLLM</h1>
        <button onClick={toggleSidebar} className="lg:hidden text-gray-400 hover:text-white p-1 rounded-full">
          <X size={24} />
        </button>
      </div>

      <div className="p-4 space-y-2 flex-grow overflow-y-auto">
        <button
          onClick={() => { loadConversation(null); setPage('chat'); toggleSidebar(false); }}
          className="w-full flex items-center p-3 rounded-xl bg-blue-700 hover:bg-blue-800 text-white font-medium transition-colors shadow-md"
        >
          <Plus size={20} className="mr-2" />
          New Chat
        </button>

        <div className="text-xs font-semibold text-gray-500 pt-4 uppercase">History</div>
        <div className="space-y-1">
          {conversations.map((chat) => (
            <div 
                 key={chat.id} 
                 className="flex items-center p-3 rounded-xl text-sm hover:bg-gray-800 cursor-pointer transition-colors"
                 onClick={() => { loadConversation(chat.id); setPage('chat'); toggleSidebar(false); }}>
              <MessageSquare size={16} className="mr-3 text-gray-500" />
              <span className="truncate">{chat.title}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="p-4 border-t border-gray-800 space-y-1">
        {navItems.map(item => {
            if (user && (user.role === 'admin' || user.role === item.role)) {
                return (
                    <button
                        key={item.page}
                        onClick={() => { setPage(item.page); toggleSidebar(false); }}
                        className="w-full flex items-center p-3 rounded-xl text-gray-300 hover:bg-gray-800 transition-colors"
                    >
                        <item.icon size={20} className="mr-3" />
                        {item.name}
                    </button>
                );
            }
            return null;
        })}

        <div className="flex items-center p-3 rounded-xl bg-gray-800">
          <User size={20} className="mr-3 text-blue-400" />
          <div>
            <div className="text-sm font-semibold">{user?.username}</div>
            <div className="text-xs text-gray-500 capitalize">{user?.role}</div>
          </div>
        </div>
        <button
          onClick={logout}
          className="w-full flex items-center p-3 rounded-xl text-red-400 hover:bg-gray-800 transition-colors mt-1"
        >
          <LogOut size={20} className="mr-3" />
          Log Out
        </button>
      </div>
    </div>
  );
};

const InputBox = ({ onSend, loading }) => {
  const [prompt, setPrompt] = useState('');

  const handleSend = () => {
    if (prompt.trim()) {
      onSend(prompt.trim());
      setPrompt('');
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };
  
  const isDisabled = !prompt.trim() || loading;

  return (
    <div className="w-full max-w-4xl px-4 pb-6 mx-auto">
      <div className="relative bg-white rounded-3xl shadow-xl border border-gray-200">
        <textarea
          className="w-full resize-none p-4 pr-16 text-gray-700 rounded-3xl focus:outline-none placeholder-gray-400 transition-all duration-150"
          rows={3}
          placeholder="Message PocketLLM... (Shift + Enter for newline)"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={handleKeyPress}
          disabled={loading}
        />
        <button
          onClick={handleSend}
          disabled={isDisabled}
          className="absolute right-4 bottom-4 p-3 bg-blue-600 text-white rounded-full hover:bg-blue-700 transition-colors disabled:bg-gray-400 shadow-lg"
        >
          {loading ? (
            <Loader2 size={24} className="animate-spin" />
          ) : (
            <Send size={24} />
          )}
        </button>
      </div>
      <p className="text-xs text-center text-gray-500 mt-2">
        PocketLLM can make mistakes. Consider checking important information.
      </p>
    </div>
  );
};

// --- 3. PAGES (Containers) ---

const ChatPage = ({ conversationId, setConversationId }) => {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modelName, setModelName] = useState("llama2"); // Default model
  const { token } = useContext(AuthContext);
  const messagesEndRef = useRef(null);

  // Scroll to bottom effect
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };
  
  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Load message history when conversationId changes
  useEffect(() => {
    if (conversationId) {
      setLoading(true);
      fetch(`${API_URL}/chat/conversations/${conversationId}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      .then(res => res.json())
      .then(data => {
        setMessages(data.messages || []);
        setLoading(false);
      })
      .catch(err => {
        console.error("Error fetching conversation:", err);
        setLoading(false);
      });
    } else {
      setMessages([]); // Start a new, empty chat
    }
  }, [conversationId, token]);

  // Main chat streaming function
  const handleSend = async (newPrompt) => {
    setLoading(true);

    // 1. Add user message to UI immediately
    const newUserMessage = { id: Date.now(), role: 'user', content: newPrompt };
    setMessages((prev) => [...prev, newUserMessage]);

    // 2. Add a temporary "thinking" message for the model
    const modelThinkingMessageId = Date.now() + 1;
    setMessages((prev) => [...prev, { id: modelThinkingMessageId, role: 'model', content: '' }]);

    // 3. Prepare the request
    const payload = {
      conversation_id: conversationId, // Can be null for a new chat
      content: newPrompt,
      model_name: modelName
    };

    try {
      // 4. Send the prompt to the streaming endpoint
      const response = await fetch(`${API_URL}/chat/send`, {
        method: 'POST',
        headers: { 
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload)
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      // 5. Read the stream
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let fullResponse = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        
        const chunk = decoder.decode(value);
        fullResponse += chunk;

        // Update the last "thinking" message with the new content
        setMessages((prev) => 
          prev.map((msg) => 
            msg.id === modelThinkingMessageId ? { ...msg, content: fullResponse } : msg
          )
        );
      }
      
      // After stream is done, we'd ideally get the new conversation_id
      // Our backend chat_service is designed to create/add messages,
      // but the router doesn't return the new conversation ID.
      // For now, we'll just reload the history on next new chat.
      // A more advanced version would have the API return the convo object.
      
    } catch (err) {
      console.error("Error streaming chat:", err);
      // Update the "thinking" message with an error
      setMessages((prev) => 
        prev.map((msg) => 
          msg.id === modelThinkingMessageId ? { ...msg, content: `Error: ${err.message}` } : msg
        )
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full bg-white">
      {/* Conversation Thread */}
      <div className="flex-grow overflow-y-auto p-6 space-y-6">
        <div className="w-full max-w-4xl mx-auto flex flex-col items-start">
            <select 
              value={modelName}
              onChange={(e) => setModelName(e.target.value)}
              className="p-2 border rounded-xl text-sm mb-6 shadow-sm"
            >
                <option value="llama2">Model: llama2 (Default)</option>
                <option value="mistral">Model: mistral</option>
            </select>
            {messages.map((msg) => <Message key={msg.id} message={msg} />)}
            <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input Area */}
      <div className="flex-shrink-0 border-t bg-gray-50 pt-4">
        <InputBox onSend={handleSend} loading={loading} />
      </div>
    </div>
  );
};

// Placeholder for Admin Dashboard
const AdminDashboard = () => {
    const { user } = useContext(AuthContext);
    if (user?.role !== 'admin') {
        return <div className="p-8 text-center text-red-500">Access Denied: Admin role required.</div>;
    }
    // We would fetch logs from /api/admin/logs here
    return <div className="p-8"><h2 className="text-2xl font-bold">Admin Dashboard (Logs)</h2></div>;
};

// Placeholder for Developer Console
const DeveloperConsole = () => {
    const { user } = useContext(AuthContext);
    if (user?.role !== 'admin' && user?.role !== 'developer') {
        return <div className="p-8 text-center text-red-500">Access Denied: Developer or Admin role required.</div>;
    }
    // We would fetch API keys from /api/developer/keys here
    return <div className="p-8"><h2 className="text-2xl font-bold">Developer Console (API Keys)</h2></div>;
};

// --- 4. LANDING PAGE (Login/Register) ---

const LandingPage = () => {
    const { login } = useContext(AuthContext);
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [isRegister, setIsRegister] = useState(false);
    const [error, setError] = useState(null);
    const [loading, setLoading] = useState(false);
    
    const handleSubmit = async (e) => {
        e.preventDefault();
        setError(null);
        setLoading(true);
        
        const endpoint = isRegister ? 'register' : 'login';
        
        try {
            if (isRegister) {
                // --- Registration ---
                const res = await fetch(`${API_URL}/auth/register`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, password, role: 'user' }) // Default 'user' role
                });
                
                if (!res.ok) {
                    const errorData = await res.json();
                    throw new Error(errorData.detail || 'Registration failed.');
                }
                
                alert('Registration successful! Please log in.');
                setIsRegister(false);
                setUsername('');
                setPassword('');
            
            } else {
                // --- Login ---
                const formBody = new URLSearchParams();
                formBody.append('username', username);
                formBody.append('password', password);

                const res = await fetch(`${API_URL}/auth/login`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                    body: formBody.toString()
                });
                
                if (!res.ok) {
                    const errorData = await res.json();
                    throw new Error(errorData.detail || 'Login failed. Check credentials.');
                }

                const tokenData = await res.json();
                
                // We have a token, now get the user's full details
                const userRes = await fetch(`${API_URL}/auth/me`, {
                    headers: { Authorization: `Bearer ${tokenData.access_token}` }
                });
                
                if (!userRes.ok) {
                    throw new Error('Could not fetch user profile after login.');
                }
                
                const userData = await userRes.json();
                
                // Call context login to save state and token
                login(tokenData, userData);
            }
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="flex items-center justify-center min-h-screen bg-gray-100">
            <form onSubmit={handleSubmit} className="w-full max-w-md p-8 space-y-6 bg-white rounded-xl shadow-2xl">
                <h1 className="text-4xl font-extrabold text-center text-gray-900">PocketLLM</h1>
                <p className="text-center text-gray-600">{isRegister ? "Create Your Account" : "Sign In to AI Portal"}</p>
                
                {error && (
                    <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-xl relative" role="alert">
                        <span className="block sm:inline">{error}</span>
                    </div>
                )}

                <div className="space-y-4">
                    <input 
                        type="text" 
                        placeholder="Username (e.g., testuser)" 
                        value={username}
                        onChange={(e) => setUsername(e.target.value)}
                        className="w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-blue-500 focus:border-blue-500"
                        required
                    />
                    <input 
                        type="password" 
                        placeholder="Password (e.g., password123)" 
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        className="w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-blue-500 focus:border-blue-500"
                        required
                    />
                </div>

                <button
                    type="submit"
                    disabled={loading}
                    className="w-full py-3 bg-blue-600 text-white font-semibold rounded-xl hover:bg-blue-700 transition-colors shadow-lg disabled:bg-gray-400 flex items-center justify-center"
                >
                    {loading ? (
                        <Loader2 className="w-6 h-6 animate-spin mr-2" />
                    ) : (
                        isRegister ? 'Register' : 'Log In'
                    )}
                </button>

                <p className="text-center text-sm text-gray-500">
                    {isRegister ? (
                        <>Already have an account? <span className="text-blue-600 cursor-pointer hover:underline" onClick={() => {setIsRegister(false); setError(null);}}>Sign In</span></>
                    ) : (
                        <>Don't have an account? <span className="text-blue-600 cursor-pointer hover:underline" onClick={() => {setIsRegister(true); setError(null);}}>Register Here</span></>
                    )}
                </p>
            </form>
        </div>
    );
};


// --- 5. MAIN APP ---

const App = () => {
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [currentPage, setCurrentPage] = useState('chat');
  const [conversations, setConversations] = useState([]);
  const [currentConversationId, setCurrentConversationId] = useState(null);
  
  const { isAuthenticated, isAuthReady, token } = useContext(AuthContext);

  const toggleSidebar = () => setIsSidebarOpen(!isSidebarOpen);

  // Fetch conversation history when user is authenticated
  useEffect(() => {
    if (isAuthenticated) {
      fetch(`${API_URL}/chat/conversations`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      .then(res => res.json())
      .then(data => setConversations(data))
      .catch(err => console.error("Error fetching conversations:", err));
    }
  }, [isAuthenticated, token]);

  const loadConversation = (id) => {
    setCurrentConversationId(id);
    setCurrentPage('chat');
  };

  const renderPage = () => {
    switch (currentPage) {
      case 'chat':
        return <ChatPage 
                  conversationId={currentConversationId} 
                  setConversationId={setCurrentConversationId} 
                />;
      case 'admin':
        return <AdminDashboard />;
      case 'developer':
        return <DeveloperConsole />;
      default:
        return <ChatPage 
                  conversationId={currentConversationId} 
                  setConversationId={setCurrentConversationId} 
                />;
    }
  };

  // Show loading spinner while auth is checking
  if (!isAuthReady) {
      return (
          <div className="flex items-center justify-center min-h-screen bg-gray-100">
              <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
          </div>
      );
  }

  // If auth is ready and user is not logged in, show LandingPage
  if (!isAuthenticated) {
    return <LandingPage />;
  }

  // User is authenticated, show the main app
  return (
    <div className="flex h-screen overflow-hidden antialiased font-sans">
      <Sidebar
        isSidebarOpen={isSidebarOpen}
        toggleSidebar={() => setIsSidebarOpen(false)}
        setPage={setCurrentPage}
        conversations={conversations}
        loadConversation={loadConversation}
      />

      {isSidebarOpen && (
        <div className="fixed inset-0 bg-black opacity-50 z-40 lg:hidden" onClick={toggleSidebar} />
      )}

      <div className={`flex flex-col flex-1 transition-all duration-300 ${isSidebarOpen ? 'lg:ml-64' : 'lg:ml-0'}`}>
        <header className="lg:hidden p-4 bg-gray-900 text-white shadow-md flex items-center justify-between">
          <button onClick={toggleSidebar} className="p-2 rounded-full hover:bg-gray-800">
            <Menu size={24} />
          </button>
          <h1 className="text-xl font-bold">PocketLLM</h1>
        </header>

        <main className="flex-1 overflow-y-auto">
            {renderPage()}
        </main>
      </div>
    </div>
  );
};

// Export the App wrapped in the AuthProvider
const Root = () => (
    <AuthProvider>
        <App />
    </AuthProvider>
);

export default Root;