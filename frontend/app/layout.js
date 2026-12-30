import "./style.css";
export const metadata = {title: "SetuConnect", description: "Fictional business application journey"};
export default function Layout({children}) {
  return <html lang="en"><body>
    <header><a href="/" className="brand"><span className="mark">S</span> SetuConnect</a><span className="demo">DEMO WORKSPACE</span></header>
    <main>{children}</main>
    <footer>SetuConnect · Fictional demonstration · No real government submissions</footer>
  </body></html>;
}
