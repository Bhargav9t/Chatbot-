import React from 'react';

const ProductCard = ({ product }) => {
    // Generate random rating for Flipkart mockup realism
    const rating = product.rating || (Math.random() * 2 + 3).toFixed(1);
    const numReviews = Math.floor(Math.random() * 5000) + 100;
    
    return (
        <div className="w-[240px] flex-shrink-0 snap-center bg-white border border-gray-200 rounded-sm overflow-hidden shadow-sm flex flex-col mt-2 hover:shadow-md transition-shadow">
            <div className="p-3 flex flex-col h-full space-y-2">
                <div className="flex-1">
                    <h4 className="text-[13px] font-medium text-[#212121] leading-snug line-clamp-2 hover:text-[#2874f0] cursor-pointer">
                        {product.name || product.product_name || "Unknown Product"}
                    </h4>
                </div>
                
                <div className="flex items-center space-x-1.5 mt-1">
                    <div className="bg-[#388e3c] text-white text-[11px] font-bold px-1.5 py-0.5 rounded-sm flex items-center space-x-0.5">
                        <span>{rating}</span>
                        <svg className="w-2.5 h-2.5" fill="currentColor" viewBox="0 0 20 20"><path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z"></path></svg>
                    </div>
                    <span className="text-[#878787] text-[11px]">({numReviews})</span>
                </div>

                <div className="flex items-center space-x-2 mt-1">
                    <span className="text-[#212121] font-bold text-[16px]">
                        {product.price_inr || product.price || "N/A"}
                    </span>
                </div>

                <p className="text-[11px] text-[#878787] line-clamp-1">
                    {product.description || "Free Delivery"}
                </p>

                <div className="pt-2 mt-auto">
                    <button className="w-full bg-[#ff9f00] hover:bg-[#fb641b] text-white text-[13px] font-bold py-2 rounded-sm transition-colors shadow-sm">
                        VIEW DETAILS
                    </button>
                </div>
            </div>
        </div>
    );
};

export default ProductCard;
