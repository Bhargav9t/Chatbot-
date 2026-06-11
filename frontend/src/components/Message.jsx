import { motion } from 'framer-motion';
import { User, HelpCircle } from 'lucide-react';
import ProductCard from './ProductCard';

const Message = ({ text, isBot, source, products }) => {
    return (
        <motion.div 
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ type: "spring", stiffness: 400, damping: 30 }}
            className={`flex w-full mt-3 space-x-2 max-w-[90%] ${isBot ? 'justify-start' : 'justify-end ml-auto'}`}
        >
            {isBot && (
                <div className="flex-shrink-0 h-7 w-7 rounded-full bg-blue-50 flex items-center justify-center text-[#2874f0] border border-blue-100">
                    <HelpCircle size={16} />
                </div>
            )}
            
            <div className={`flex flex-col ${isBot ? 'items-start' : 'items-end'}`}>
                <div className={`px-4 py-2.5 rounded-2xl text-[14px] whitespace-pre-line leading-relaxed shadow-sm ${
                    isBot
                        ? 'bg-white text-[#212121] rounded-tl-sm border border-gray-100'
                        : 'bg-[#2874f0] text-white rounded-tr-sm'
                    }`}>
                    {text}
                </div>
                
                {/* Render Products if they exist */}
                {isBot && products && products.length > 0 && (
                    <div className="mt-2 w-full flex overflow-x-auto snap-x space-x-3 pb-2 scrollbar-thin">
                        {products.map((product, idx) => (
                            <ProductCard key={idx} product={product} />
                        ))}
                    </div>
                )}

                {isBot && source && (
                    <p className="text-[10px] text-[#878787] mt-1 ml-1 text-left uppercase font-medium">
                        Source: {source}
                    </p>
                )}
            </div>

            {!isBot && (
                <div className="flex-shrink-0 h-7 w-7 rounded-full bg-gray-200 flex items-center justify-center text-gray-500">
                    <User size={16} />
                </div>
            )}
        </motion.div>
    );
};

export default Message;
