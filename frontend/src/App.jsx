import React from 'react';
import ChatWindow from './components/ChatWindow';
import { ShoppingCart, HelpCircle } from 'lucide-react';

function App() {
  return (
    <div className="min-h-screen bg-[#f1f3f6] flex flex-col font-sans">
      
      {/* Flipkart Style Header */}
      <header className="bg-[#2874f0] text-white py-3 px-6 shadow-md flex justify-between items-center sticky top-0 z-40">
        <div className="flex flex-col">
            <div className="flex items-center space-x-1 font-bold text-xl tracking-tight italic">
                <span>Flipkart</span>
            </div>
            <span className="text-[11px] hover:underline cursor-pointer flex items-center space-x-1 italic text-gray-200">
                Explore <span className="text-[#ffe11b] font-bold ml-1">Plus</span>
            </span>
        </div>
        <div className="hidden md:flex flex-1 max-w-2xl mx-6">
            <div className="w-full bg-white rounded-sm flex items-center px-4 py-2 shadow-sm">
                <input type="text" placeholder="Search for products, brands and more" className="w-full focus:outline-none text-black text-sm" disabled />
                <ShoppingCart className="text-[#2874f0] ml-2" size={20} />
            </div>
        </div>

      </header>

      {/* Main Content Dashboard */}
      <main className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 lg:p-8 flex flex-col items-center justify-center">
      </main>

      <ChatWindow />
    </div>
  );
}

export default App;
