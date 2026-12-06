from typing import Dict, Type

from .aihot import AihotCrawler
from .anquanke import AnquankeCrawler
from .autohome import AutohomeCrawler
from .baidu import BaiduNewsCrawler
from .bbc_zh import BbcChineseCrawler
from .bilibili import BilibiliCrawler
from .bing import BingCrawler
from .cctv import CctvCrawler
from .chinanews import ChinaNewsCrawler
from .crawler import Crawler
from .csdn import CsdnCrawler
from .douban import DouBanCrawler
from .dongchedi import DongchediCrawler
from .douyin import DouYinCrawler
from .devto import DevToCrawler
from .freebuf import FreebufCrawler
from .ftpojie import FtPoJieCrawler
from .github import GithubCrawler
from .guokr import GuokrCrawler
from .hackernews import HackerNewsCrawler
from .hellogithub import HelloGitHubCrawler
from .huggingface import HuggingFaceCrawler
from .hupu import HuPuCrawler
from .huxiu import HuxiuCrawler
from .ifanr import iFanrCrawler
from .ifeng import IfengCrawler
from .iqiyi import IQiyiCrawler
from .ithome import IthomeCrawler
from .jiemian import JiemianCrawler
from .jingji21 import Jingji21Crawler
from .jinritoutiao import JinRiTouTiaoCrawler
from .jin10 import Jin10Crawler
from .juejin import JueJinCrawler
from .jinse import JinseCrawler
from .kuaishou import KuaishouCrawler
from .linuxdo import LinuxDoCrawler
from .lobsters import LobstersCrawler
from .mastodon import MastodonCrawler
from .netease import NeteaseCrawler
from .nowcoder import NowCoderCrawler
from .oschina import OschinaCrawler
from .people import PeopleCrawler
from .producthunt import ProductHuntCrawler
from .qqmusic import QQMusicCrawler
from .secpulse import SecpulseCrawler
from .sina import SinaCrawler
from .smzdm import SmzdmCrawler
from .sspai import ShaoShuPaiCrawler
from .sohu import SohuCrawler
from .solidot import SolidotCrawler
from .stackoverflow import StackOverflowCrawler
from .steam import SteamCrawler
from .taptap import TapTapCrawler
from .tenxunwang import TenXunWangCrawler
from .thepaper import ThePaperCrawler
from .tieba import TieBaCrawler
from .tskr import TsKrCrawler
from .vtex import VtexCrawler
from .wallstreetcn import WallStreetCNCrawler
from .weibo import WeiboCrawler
from .weixin import WeiXinCrawler
from .xianzhi import XianzhiCrawler
from .xinhua import XinhuaCrawler
from .zhihu import ZhiHuCrawler
from .sina_finance import SinaFinanceCrawler
from .eastmoney import EastMoneyCrawler
from .xueqiu import XueqiuCrawler
from .yicai import YicaiCrawler
from .cls import CLSCrawler
from .woshipm import WoshipmCrawler


class CrawlerRegister:
    def __init__(self):
        self.crawlers = {}
    
    def register(self) -> Dict[str, Crawler]:
        """注册所有爬虫"""
        crawler_map = {
            "baidu": BaiduNewsCrawler(),
            "shaoshupai": ShaoShuPaiCrawler(),
            "weibo": WeiboCrawler(),
            "zhihu": ZhiHuCrawler(),
            "36kr": TsKrCrawler(),
            "52pojie": FtPoJieCrawler(),
            "bilibili": BilibiliCrawler(),
            "douban": DouBanCrawler(),
            "hupu": HuPuCrawler(),
            "tieba": TieBaCrawler(),
            "juejin": JueJinCrawler(),
            "douyin": DouYinCrawler(),
            "v2ex": VtexCrawler(),
            "jinritoutiao": JinRiTouTiaoCrawler(),
            "tenxunwang": TenXunWangCrawler(),
            "stackoverflow": StackOverflowCrawler(),
            "github": GithubCrawler(),
            "hackernews": HackerNewsCrawler(),
            "sina_finance": SinaFinanceCrawler(),
            "eastmoney": EastMoneyCrawler(),
            "xueqiu": XueqiuCrawler(),
            "cls": CLSCrawler(),
            "devto": DevToCrawler(),
            "lobsters": LobstersCrawler(),
            "mastodon": MastodonCrawler(),
            "jinse": JinseCrawler(),
            "ithome": IthomeCrawler(),
            "thepaper": ThePaperCrawler(),
            "jin10": Jin10Crawler(),
            "wallstreetcn": WallStreetCNCrawler(),
            "solidot": SolidotCrawler(),
            "linuxdo": LinuxDoCrawler(),
            "hellogithub": HelloGitHubCrawler(),
            "nowcoder": NowCoderCrawler(),
            "sina": SinaCrawler(),
            "netease": NeteaseCrawler(),
            "kuaishou": KuaishouCrawler(),
            "guokr": GuokrCrawler(),
            "ifeng": IfengCrawler(),
            "cctv": CctvCrawler(),
            "sohu": SohuCrawler(),
            "people": PeopleCrawler(),
            "xinhua": XinhuaCrawler(),
            "21jingji": Jingji21Crawler(),
            "chinanews": ChinaNewsCrawler(),
            "yicai": YicaiCrawler(),
            "huxiu": HuxiuCrawler(),
            "ifanr": iFanrCrawler(),
            "jiemian": JiemianCrawler(),
            "bbc_zh": BbcChineseCrawler(),
            "smzdm": SmzdmCrawler(),
            "qqmusic": QQMusicCrawler(),
            "steam": SteamCrawler(),
            "taptap": TapTapCrawler(),
            "iqiyi": IQiyiCrawler(),
            "producthunt": ProductHuntCrawler(),
            "huggingface": HuggingFaceCrawler(),
            "woshipm": WoshipmCrawler(),
            "autohome": AutohomeCrawler(),
            "dongchedi": DongchediCrawler(),
            "aihot": AihotCrawler(),
            "csdn": CsdnCrawler(),
            "oschina": OschinaCrawler(),
            "xianzhi": XianzhiCrawler(),
            "anquanke": AnquankeCrawler(),
            "freebuf": FreebufCrawler(),
            "secpulse": SecpulseCrawler(),
            "bing": BingCrawler(),
        }
        
        self.crawlers = crawler_map
        return self.crawlers

    def get_crawlers(self):
        return self.register().values()
