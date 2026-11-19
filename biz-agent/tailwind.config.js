export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: { extend: {
    colors: {
      forest: { 50:'#EEF4F0',100:'#DCE8E0',200:'#B9D1C2',500:'#2F6B50',600:'#25573F',700:'#1D4632',800:'#16352A',900:'#0F251C' },
      sage: { 50:'#F4F6F1',100:'#E7ECE2',200:'#D3DCCB',300:'#B7C4AC',400:'#97A98A' },
      paper: '#F7F7F2', ink: '#1C2420', mute: '#5E6B63',
      ok:'#2F7D4F', warn:'#B7791F', bad:'#B4443A'
    },
    fontFamily: { sans:['"Plus Jakarta Sans"','system-ui','sans-serif'], display:['"Bricolage Grotesque"','"Plus Jakarta Sans"','sans-serif'] }
  } }, plugins: []
}
