import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { MessageCircle, X, Send, HelpCircle } from 'lucide-react';
import Message from './Message';
import ApiConfig from '../ApiConfig';

const QUICK_ACTIONS = [
    "Track my order",
    "Show me running shoes",
    "What is the return policy?",
];

const ChatWindow = () => {
    const [isOpen, setIsOpen] = useState(false);
    const [messages, setMessages] = useState([
        { text: "Hi! I'm your Flipkart Support Assistant. How can I help you today?", isBot: true }
    ]);
    const [input, setInput] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const messagesEndRef = useRef(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages, isLoading]);

    const toggleChat = () => setIsOpen(!isOpen);

    const handleQuickAction = (actionText) => {
        setInput(actionText);
    };

    const sendMessage = async (e) => {
        if (e) e.preventDefault();
        if (!input.trim() || isLoading) return;

        const userMessage = input.trim();
        setMessages(prev => [...prev, { text: userMessage, isBot: false }]);
        setInput('');
        setIsLoading(true);

        try {
            const response = await fetch(`${ApiConfig.API_BASE_URL}/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: userMessage }),
            });

            if (!response.ok) throw new Error('API Error');

            const data = await response.json();
            setMessages(prev => [
                ...prev,
                {
                    text: data.response,
                    isBot: true,
                    source: data.source || data.intent,
                    products: data.products || []
                }
            ]);
        } catch (error) {
            console.error('Chat error:', error);
            setMessages(prev => [
                ...prev,
                { text: "Sorry, I'm having trouble connecting to the server.", isBot: true, source: "System_Error" }
            ]);
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="fixed bottom-6 right-6 z-50 font-sans">
            <AnimatePresence>
                {!isOpen && (
                    <motion.button
                        initial={{ scale: 0, opacity: 0 }}
                        animate={{ scale: 1, opacity: 1 }}
                        exit={{ scale: 0, opacity: 0 }}
                        whileHover={{ scale: 1.05 }}
                        whileTap={{ scale: 0.95 }}
                        onClick={toggleChat}
                        className="bg-[#2874f0] text-white p-4 rounded-full shadow-lg relative group"
                        aria-label="Open Chat Support"
                    >
                        <MessageCircle size={30} fill="currentColor" className="text-white" />
                    </motion.button>
                )}
            </AnimatePresence>

            <AnimatePresence>
                {isOpen && (
                    <motion.div 
                        initial={{ opacity: 0, y: 40, scale: 0.95 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: 20, scale: 0.95 }}
                        transition={{ type: "spring", stiffness: 400, damping: 30 }}
                        className="w-[380px] h-[600px] flex flex-col rounded-lg shadow-2xl overflow-hidden border border-gray-200 bg-[#f1f3f6]"
                    >
                        {/* Header */}
                        <div className="px-4 py-3 flex justify-between items-center bg-[#2874f0] text-white">
                            <div className="flex items-center space-x-2">
                                <div className="bg-white p-1 rounded-full">
                                    <HelpCircle className="text-[#2874f0]" size={18} />
                                </div>
                                <div>
                                    <h2 className="font-bold text-[15px] tracking-tight">Flipkart Support</h2>
                                </div>
                            </div>
                            <button
                                onClick={toggleChat}
                                className="text-blue-100 hover:text-white transition-colors p-1.5 hover:bg-blue-600 rounded-full"
                            >
                                <X size={20} />
                            </button>
                        </div>

                        {/* Messages Area */}
                        <div className="flex-1 p-4 overflow-y-auto scrollbar-thin">
                            <div className="flex flex-col space-y-1 pb-2">
                                <div className="text-center text-[11px] text-[#878787] font-medium uppercase mb-4">Today</div>
                                
                                {messages.map((msg, index) => (
                                    <Message
                                        key={index}
                                        text={msg.text}
                                        isBot={msg.isBot}
                                        source={msg.source}
                                        products={msg.products}
                                    />
                                ))}

                                {isLoading && (
                                    <motion.div 
                                        initial={{ opacity: 0, y: 10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        className="flex w-full mt-3 space-x-2 max-w-[85%] justify-start items-end"
                                    >
                                        <div className="flex-shrink-0 h-7 w-7 rounded-full bg-blue-50 flex items-center justify-center text-[#2874f0] border border-blue-100">
                                            <HelpCircle size={14} />
                                        </div>
                                        <div className="px-4 py-3 bg-white rounded-2xl rounded-tl-sm border border-gray-100 shadow-sm">
                                            <div className="flex space-x-1.5 h-3 items-center">
                                                <motion.span animate={{ opacity: [0.3, 1, 0.3] }} transition={{ repeat: Infinity, duration: 1.2, delay: 0 }} className="w-1.5 h-1.5 bg-[#878787] rounded-full"></motion.span>
                                                <motion.span animate={{ opacity: [0.3, 1, 0.3] }} transition={{ repeat: Infinity, duration: 1.2, delay: 0.2 }} className="w-1.5 h-1.5 bg-[#878787] rounded-full"></motion.span>
                                                <motion.span animate={{ opacity: [0.3, 1, 0.3] }} transition={{ repeat: Infinity, duration: 1.2, delay: 0.4 }} className="w-1.5 h-1.5 bg-[#878787] rounded-full"></motion.span>
                                            </div>
                                        </div>
                                    </motion.div>
                                )}
                                <div ref={messagesEndRef} />
                            </div>
                        </div>

                        {/* Input Area */}
                        <div className="p-3 bg-white border-t border-gray-200">
                            
                            {messages.length < 3 && !isLoading && (
                                <motion.div 
                                    initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}
                                    className="flex space-x-2 overflow-x-auto scrollbar-thin pb-3 mb-1"
                                >
                                    {QUICK_ACTIONS.map((action, i) => (
                                        <button 
                                            key={i}
                                            onClick={() => handleQuickAction(action)}
                                            className="flex-shrink-0 text-[12px] px-3 py-1.5 bg-white border border-[#2874f0] text-[#2874f0] hover:bg-[#2874f0] hover:text-white rounded-full transition-colors whitespace-nowrap font-medium"
                                        >
                                            {action}
                                        </button>
                                    ))}
                                </motion.div>
                            )}

                            <form onSubmit={sendMessage} className="relative flex items-center">
                                <input
                                    type="text"
                                    value={input}
                                    onChange={(e) => setInput(e.target.value)}
                                    placeholder={isLoading ? "Bot is typing..." : "Type your message..."}
                                    disabled={isLoading}
                                    className="w-full bg-white text-[#212121] rounded-full py-2.5 pl-4 pr-12 focus:outline-none placeholder-gray-400 text-[14px] border border-gray-300 focus:border-[#2874f0] disabled:opacity-60 disabled:bg-gray-50 disabled:cursor-not-allowed"
                                />
                                <AnimatePresence>
                                    {input.trim() && (
                                        <motion.button
                                            initial={{ scale: 0, opacity: 0 }}
                                            animate={{ scale: 1, opacity: 1 }}
                                            exit={{ scale: 0, opacity: 0 }}
                                            type="submit"
                                            disabled={isLoading}
                                            className="absolute right-1.5 p-1.5 text-[#2874f0] hover:bg-blue-50 rounded-full disabled:opacity-50 transition-colors"
                                        >
                                            <Send size={20} />
                                        </motion.button>
                                    )}
                                </AnimatePresence>
                            </form>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
};

export default ChatWindow;
