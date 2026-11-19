export const kes = (n) => 'KES ' + Math.round(n).toLocaleString('en-KE')
export const kesShort = (n) => n >= 1e6 ? `KES ${(n/1e6).toFixed(1)}M` : n >= 1e3 ? `KES ${Math.round(n/1e3)}K` : kes(n)
