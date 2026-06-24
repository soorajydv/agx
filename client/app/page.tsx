import Link from "next/link";

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col bg-[linear-gradient(135deg,#fbfbff_0%,#f4f1ff_46%,#ffffff_100%)]">
      <header className="fixed left-0 right-0 top-0 z-50 border-b border-white/70 bg-white/75 backdrop-blur-xl">
        <div className="container mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex h-16 items-center justify-between">
            <Link href="/" className="flex items-center gap-2">
              <div className="h-8 w-8 rounded-lg premium-gradient flex items-center justify-center">
                <span className="text-white font-bold text-sm">AG</span>
              </div>
              <span className="font-bold text-lg hidden sm:block">AGX Marketplace</span>
            </Link>
            <nav className="flex items-center gap-3 sm:gap-4">
              <Link href="/login" className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors">
                Sign In
              </Link>
              <Link
                href="/register"
                className="inline-flex items-center justify-center rounded-lg bg-violet-600 px-4 py-2 text-sm font-bold text-primary-foreground shadow-lg shadow-violet-950/20 transition-all duration-200 hover:bg-violet-500"
              >
                Get Started
              </Link>
            </nav>
          </div>
        </div>
      </header>

      <section className="relative flex min-h-screen items-center overflow-hidden pt-16">
        <div className="container mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="max-w-4xl mx-auto text-center py-20">
            <div className="mb-8 inline-flex items-center gap-2 rounded-full border border-violet-200 bg-white/80 px-4 py-1.5 text-sm font-bold text-violet-700 shadow-sm animate-in">
              <span className="h-2 w-2 rounded-full bg-green-500 animate-pulse" />
              AI-Powered Vehicle Marketplace
            </div>

            <h1 className="text-4xl sm:text-5xl md:text-6xl lg:text-7xl font-bold tracking-tight mb-6 animate-in animate-in-delay-1">
              Buy & Sell Vehicles with
              <span className="text-gradient block mt-2">AI Intelligence</span>
            </h1>

            <p className="text-lg sm:text-xl text-muted-foreground max-w-2xl mx-auto mb-10 animate-in animate-in-delay-2 leading-relaxed">
              Let our AI agents help you find the perfect vehicle or create
              listings that sell faster. Smart recommendations, real-time
              assistance, and market-aware pricing — all in one place.
            </p>

            <div className="flex flex-col sm:flex-row gap-4 justify-center animate-in animate-in-delay-3">
              <Link
                href="/buy"
                className="group inline-flex items-center justify-center gap-2 rounded-lg bg-violet-600 px-8 py-4 text-base font-bold text-primary-foreground shadow-2xl shadow-violet-950/20 transition-all duration-200 hover:scale-[1.02] hover:bg-violet-500"
              >
                <span>Start Buying</span>
                <svg className="w-4 h-4 group-hover:translate-x-1 transition-transform" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" /></svg>
              </Link>
              <Link
                href="/sell"
                className="group inline-flex items-center justify-center gap-2 rounded-lg border border-white/70 bg-white px-8 py-4 text-base font-bold shadow-sm transition-all duration-200 hover:scale-[1.02] hover:bg-violet-50"
              >
                <span>Start Selling</span>
                <svg className="w-4 h-4 group-hover:translate-x-1 transition-transform" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7l5 5m0 0l-5 5m5-5H6" /></svg>
              </Link>
            </div>
          </div>
        </div>
      </section>

      <section className="relative border-t border-white/70 bg-white/45 py-24">
        <div className="container mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold mb-4">
              How It Works
            </h2>
            <p className="text-muted-foreground max-w-xl mx-auto">
              Three simple steps to buy or sell vehicles with AI-powered assistance
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
            {[
              {
                num: "01",
                title: "AI Buy Agent",
                desc: "Chat with AI to find the perfect vehicle. Describe your needs — budget, fuel type, location — and get smart, data-driven recommendations instantly.",
                gradient: "from-blue-500 to-cyan-500",
              },
              {
                num: "02",
                title: "AI Sell Agent",
                desc: "Create perfect listings in minutes. Auto-generated titles, SEO descriptions, and market-based pricing suggestions maximize your sale potential.",
                gradient: "from-purple-500 to-pink-500",
              },
              {
                num: "03",
                title: "Smart Marketplace",
                desc: "AI agents for price prediction, fraud detection, and recommendations work together to create a trusted, efficient marketplace experience.",
                gradient: "from-amber-500 to-orange-500",
              },
            ].map((item, i) => (
              <div key={i} className="group relative">
                <div className="absolute -inset-1 rounded-lg bg-gradient-to-r from-transparent via-primary/5 to-transparent opacity-0 transition-opacity duration-500 group-hover:opacity-100" />
                <div className="card-premium relative p-8 transition-all duration-300 hover:-translate-y-1">
                  <div className={`inline-flex h-12 w-12 items-center justify-center rounded-lg bg-gradient-to-br ${item.gradient} text-lg font-bold text-white mb-5`}>
                    {item.num}
                  </div>
                  <h3 className="text-xl font-semibold mb-3">{item.title}</h3>
                  <p className="text-muted-foreground leading-relaxed text-sm">{item.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <footer className="border-t py-12">
        <div className="container mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <div className="h-8 w-8 rounded-lg premium-gradient flex items-center justify-center">
                <span className="text-white font-bold text-sm">AG</span>
              </div>
              <span className="font-semibold">AGX Marketplace</span>
            </div>
            <p className="text-sm text-muted-foreground">
              &copy; {new Date().getFullYear()} AGX. AI-Powered Vehicle Marketplace.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
