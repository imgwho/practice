'use strict'
var Koa = require('koa')
var path = require('path')
var util = require('./libs/util')
var wechat = require('./wechat/g')
var wechat_file = path.join(__dirname,'./config/wechat.txt')
if (!process.env.WECHAT_APP_ID || !process.env.WECHAT_APP_SECRET || !process.env.WECHAT_TOKEN) throw new Error('Missing WeChat settings')
var config = {
	wechat: {
		appID: process.env.WECHAT_APP_ID,
		appSecret: process.env.WECHAT_APP_SECRET,
		token: process.env.WECHAT_TOKEN,
		getAccessToken: function () {
			return util.readFileAsync(wechat_file)
		},
		saveAccessToken: function (data) {
			data = JSON.stringify(data)
			return util.writeFileAsync(wechat_file, data)
		}
	}
}
var app = new Koa()
app.use(wechat(config.wechat))
app.listen(1234)
console.log('listening：1234')