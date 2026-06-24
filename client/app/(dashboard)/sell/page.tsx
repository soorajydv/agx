"use client";

import { ChatContainer } from "@/components/chat/ChatContainer";
import { useChat } from "@/lib/hooks/use-chat";

export default function SellPage() {
  const { messages, isTyping, streamContent, sendMessage } = useChat("sell");

  return (
    <div className="mx-auto max-w-6xl p-4 sm:p-6 lg:p-8">
      <div className="mb-6 rounded-lg border border-white/70 bg-white/70 p-5 shadow-sm shadow-slate-900/5 backdrop-blur-xl">
        <p className="text-xs font-bold uppercase tracking-wide text-violet-600">Sell faster</p>
        <h1 className="mt-2 text-2xl font-black tracking-tight sm:text-3xl">AI Sell Agent</h1>
        <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
          Get help creating a perfect vehicle listing with AI-generated titles, SEO descriptions, and market-aware pricing
        </p>
      </div>

      <div className="h-[calc(100vh-16rem)] min-h-[500px]">
        <ChatContainer
          messages={messages}
          isTyping={isTyping}
          streamContent={streamContent}
          onSend={sendMessage}
          title="Sell Assistant"
          subtitle="AI-powered listing creation"
          placeholder="Tell us about your vehicle (make, model, year, mileage...)"
        />
      </div>
    </div>
  );
}
