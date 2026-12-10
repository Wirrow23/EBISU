#include "jwwdoc.h"
int main(int argc, char** argv) {
    string in = argv[1], out = "";
    JWWDocument d(in, out);
    jwBOOL ok = d.Read();
    fprintf(stderr, "read=%d version=%u zumen=%u sen=%zu enko=%zu moji=%zu scale0=%g\n", (int)ok, d.Header.JW_DATA_VERSION, d.Header.m_nZumen,
            d.vSen.size(), d.vEnko.size(), d.vMoji.size(), d.Header.GLay[0].m_adScale);
    d.ifs->clear(); fprintf(stderr,"consumed=%lld\n",(long long)d.ifs->tellg());
    for (auto& s : d.vSen) printf("S %.5f %.5f %.5f %.5f %d %d %d\n", s.m_start.x, s.m_start.y, s.m_end.x, s.m_end.y,(int)s.m_nPenStyle,(int)s.m_nPenColor,(int)s.m_nLayer);
    for (auto& e : d.vEnko) printf("E %.5f %.5f %.5f %.6f %.6f %u %d\n", e.m_start.x, e.m_start.y, e.m_dHankei, e.m_radKaishiKaku, e.m_radEnkoKaku, e.m_bZenEnFlg,(int)e.m_nPenStyle);
    return ok ? 0 : 1;
}
